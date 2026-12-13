package main

import (
	"context"
	"crypto/x509"
	"github.com/damonto/euicc-go/lpa"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestInput(t *testing.T) {
	for _, s := range []string{"LPA:1$demo.example.org$ABC-123", "LPA:1$demo.example.org$A$$1", "LPA:1$demo.example.org$B$1.2.3"} {
		if _, e := parse(input{Code: s, CC: "123"}); e != nil {
			t.Fatal(s)
		}
	}
	for _, s := range []string{"LPA:1$demo.example.org$A$$1", "LPA:1$127.0.0.1$A", "LPA:1$bad:443$A", "LPA:1$bad.net/a$B", "LPA:1$bad.net$A$B", "LPA:1$bad.net$A$1.2$2", "LPA:1$bad.net$A\nB"} {
		if _, e := parse(input{Code: s}); e == nil {
			t.Fatal(s)
		}
	}
	if !x509.NewCertPool().AppendCertsFromPEM(ci) {
		t.Fatal("no CI")
	}
}
func TestChannel(t *testing.T) {
	d := t.TempDir()
	t.Setenv("PATH", d)
	os.WriteFile(filepath.Join(d, "qmicli"), []byte(`#!/bin/sh
case "$*" in
 *--dms-get-ids) echo "IMEI: '000000000000000'";exit;;
 *1,1,81E2910003BF2200) r=61:03;;
 *1,1,01C0000003) r=BF:22:00:90:00;;
 *) exit 1;;
esac
echo "Send APDU operation successfully completed: $r"
`), 0700)
	ctx := context.Background()
	if device(ctx) != strings.Repeat("0", 15) {
		t.Fatal("device")
	}
	c, e := lpa.New(&lpa.Options{Channel: &card{ctx: ctx, ch: 1, cid: "2"}, MSS: 120})
	if e != nil {
		t.Fatal(e)
	}
	defer c.Close()
	if _, e = c.EUICCInfo2(); e != nil {
		t.Fatal(e)
	}
}
