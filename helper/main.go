// Download an SGP.22 profile on the channel already owned by the shell worker.
package main

import (
	"bytes"
	"context"
	"crypto/tls"
	"crypto/x509"
	_ "embed"
	"encoding/asn1"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"github.com/damonto/euicc-go/lpa"
	sgp "github.com/damonto/euicc-go/v2"
	"io"
	"net"
	"net/http"
	"net/netip"
	"os"
	"os/exec"
	"regexp"
	"strconv"
	"strings"
	"time"
)

//go:embed ci.pem
var ci []byte
var invalid = errors.New("invalid")
var hostRE = regexp.MustCompile("^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\\.)+[a-zA-Z]{2,63}$")
var imeiRE = regexp.MustCompile("(?im)(?:3gpp\\.imei|equipment-identifier|imei)[^0-9\\n]*([0-9]{15})(?:[^0-9]|$)")
var tokenRE = regexp.MustCompile("^[A-Za-z0-9._~-]{0,255}$")
var oidRE = regexp.MustCompile("^[0-2](?:\\.[0-9]+)+$")

type input struct{ Code, CC, Eid string }

func parse(in input) (*lpa.ActivationCode, error) {
	p := strings.Split(in.Code, "$")
	if len(p) < 3 || len(p) > 5 || p[0] != "LPA:1" || len(p[1]) > 253 || !hostRE.MatchString(p[1]) || !tokenRE.MatchString(p[2]) || len(in.CC) > 64 || strings.ContainsAny(in.CC, "\r\n\x00") {
		return nil, invalid
	}
	if len(p) >= 4 && p[3] != "" && !oidRE.MatchString(p[3]) {
		return nil, invalid
	}
	if len(p) == 5 && (p[4] != "1" || in.CC == "") {
		return nil, invalid
	}
	a := new(lpa.ActivationCode)
	if e := a.UnmarshalText([]byte(in.Code)); e != nil {
		return nil, e
	}
	a.ConfirmationCode = in.CC
	return a, nil
}

type card struct {
	cid    string
	ch     byte
	ctx    context.Context
	failed bool
}

func (c *card) Connect() error                          { return nil }
func (c *card) Disconnect() error                       { return nil }
func (c *card) OpenLogicalChannel([]byte) (byte, error) { return c.ch, nil }
func (c *card) CloseLogicalChannel(byte) error          { return nil }
func (c *card) Transmit(b []byte) ([]byte, error) {
	if len(b) < 4 {
		return nil, invalid
	}
	// Use the interindustry GET RESPONSE CLA verified on the UZ801.
	if b[1] == 0xC0 {
		b[0] &= 0x7f
	}
	ctx, cancel := context.WithTimeout(c.ctx, 45*time.Second)
	defer cancel()
	out, e := exec.CommandContext(ctx, "qmicli", "-p", "-d", "/dev/wwan0qmi0", "--client-cid="+c.cid, "--client-no-release-cid", fmt.Sprintf("--uim-send-apdu=1,%d,%X", c.ch, b)).Output()
	if e != nil {
		c.failed = true
		return nil, e
	}
	for _, line := range strings.Split(string(out), "\n") {
		if v, ok := strings.CutPrefix(line, "Send APDU operation successfully completed: "); ok {
			r, err := hex.DecodeString(strings.ReplaceAll(strings.TrimSpace(v), ":", ""))
			if err == nil && len(r) >= 2 {
				return r, nil
			}
		}
	}
	c.failed = true
	return nil, invalid
}
func device(ctx context.Context) string {
	for _, args := range [][]string{{"mmcli", "-m", "any", "-K"}, {"qmicli", "-p", "-d", "/dev/wwan0qmi0", "--dms-get-ids"}} {
		raw, _ := exec.CommandContext(ctx, args[0], args[1:]...).Output()
		if m := imeiRE.FindSubmatch(raw); len(m) > 1 {
			return string(m[1])
		}
	}
	return ""
}

// Filter resolved addresses at dial time. Never forward credentials on a redirect.
func dial(ctx context.Context, network, address string) (net.Conn, error) {
	host, port, e := net.SplitHostPort(address)
	if e != nil || port != "443" || !hostRE.MatchString(host) {
		return nil, invalid
	}
	ips, e := net.DefaultResolver.LookupNetIP(ctx, "ip", host)
	if e != nil {
		return nil, e
	}
	for _, ip := range ips {
		ip = ip.Unmap()
		if !ip.IsGlobalUnicast() || ip.IsPrivate() || netip.MustParsePrefix("100.64.0.0/10").Contains(ip) || netip.MustParsePrefix("198.18.0.0/15").Contains(ip) {
			continue
		}
		d := net.Dialer{Timeout: 8 * time.Second}
		conn, e := d.DialContext(ctx, network, net.JoinHostPort(ip.String(), port))
		if e == nil {
			return conn, nil
		}
	}
	return nil, invalid
}
func matchesOID(der []byte, oid string) bool {
	cert, e := x509.ParseCertificate(der)
	if e != nil {
		return false
	}
	for _, ext := range cert.Extensions {
		if ext.Id.String() != "2.5.29.17" {
			continue
		}
		var entries []asn1.RawValue
		if _, e := asn1.Unmarshal(ext.Value, &entries); e != nil {
			continue
		}
		for _, entry := range entries {
			if entry.Class != 2 || entry.Tag != 8 {
				continue
			}
			entry.FullBytes = nil
			entry.Class = 0
			entry.Tag = 6
			raw, _ := asn1.Marshal(entry)
			var v asn1.ObjectIdentifier
			if _, e := asn1.Unmarshal(raw, &v); e == nil && v.String() == oid {
				return true
			}
		}
	}
	return false
}

type transport struct {
	base    http.RoundTripper
	oid     string
	problem string
}

func (t *transport) RoundTrip(r *http.Request) (*http.Response, error) {
	if r.URL.Scheme != "https" || !hostRE.MatchString(r.URL.Host) {
		return nil, invalid
	}
	res, e := t.base.RoundTrip(r)
	if e != nil {
		t.problem = "dl_net"
		return nil, e
	}
	defer res.Body.Close()
	data, e := io.ReadAll(io.LimitReader(res.Body, 4<<20))
	if e != nil || len(data) >= 4<<20 {
		t.problem = "dl_net"
		return nil, invalid
	}
	if t.oid != "" && strings.HasSuffix(r.URL.Path, "/initiateAuthentication") {
		var body struct{ ServerCertificate []byte }
		if json.Unmarshal(data, &body) != nil || !matchesOID(body.ServerCertificate, t.oid) {
			t.problem = "dl_oid"
			return nil, invalid
		}
	}
	res.Body = io.NopCloser(bytes.NewReader(data))
	return res, nil
}
func progress(s string) {
	const file = "/var/run/esim801/state"
	if os.WriteFile(file+".next", []byte(fmt.Sprintf("{\"phase\":%q}\n", s)), 0600) == nil {
		os.Rename(file+".next", file)
	}
}
func run() (out string) {
	defer func() {
		if recover() != nil {
			out = "dl_unknown"
		}
	}()
	var in input
	if len(os.Args) != 4 || json.NewDecoder(io.LimitReader(os.Stdin, 4096)).Decode(&in) != nil || in.Eid != os.Args[3] || len(in.Eid) != 32 {
		return "dl_input"
	}
	a, e := parse(in)
	if e != nil {
		return "dl_input"
	}
	ch, e := strconv.Atoi(os.Args[2])
	if e != nil || ch < 1 || ch > 19 {
		return "dl_input"
	}
	ctx, cancel := context.WithTimeout(context.Background(), 12*time.Minute)
	defer cancel()
	a.IMEI = device(ctx)
	if a.IMEI == "" {
		return "dl_device"
	}
	c := &card{cid: os.Args[1], ch: byte(ch), ctx: ctx}
	client, e := lpa.New(&lpa.Options{Channel: c, MSS: 120, Timeout: 50 * time.Second})
	if e != nil {
		return "dl_init"
	}
	defer client.Close()
	roots := x509.NewCertPool()
	if !roots.AppendCertsFromPEM(ci) {
		return "dl_init"
	}
	tr := &transport{base: &http.Transport{DialContext: dial, TLSClientConfig: &tls.Config{RootCAs: roots, MinVersion: tls.VersionTLS12}}, oid: a.OID}
	client.HTTP.Client.Transport = tr
	client.HTTP.Client.CheckRedirect = func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }
	stage := "dl_auth"
	need := false
	result, e := client.DownloadProfile(ctx, a, &lpa.DownloadOptions{
		OnProgress: func(v lpa.DownloadStage) {
			stage = []string{"dl_auth", "dl_fetch", "dl_install"}[int(v)]
			progress(stage)
		},
		OnEnterConfirmationCode: func() string { need = true; return "" },
	})
	if e != nil || result == nil {
		if need {
			return "dl_cc"
		}
		if e != nil && strings.Contains(e.Error(), "InsufficientMemory") {
			return "dl_space"
		}
		if stage == "dl_install" {
			return "dl_unknown"
		}
		if c.failed {
			return "dl_card"
		}
		if tr.problem != "" {
			return tr.problem
		}
		return stage + "_error"
	}
	if result.Notification == nil {
		return "dl_pending"
	}
	progress("dl_notify")
	n := result.Notification.SequenceNumber
	pending, e := client.RetrieveNotificationList(n)
	if e != nil || len(pending) != 1 || pending[0].Notification == nil || pending[0].Notification.SequenceNumber != n || pending[0].Notification.ProfileManagementOperation != sgp.NotificationEventInstall {
		return "dl_pending"
	}
	if client.HandleNotification(pending[0]) != nil || client.RemoveNotificationFromList(n) != nil {
		return "dl_pending"
	}
	return "dl_done"
}
func main() { fmt.Println(run()) }
