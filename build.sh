#!/bin/sh
set -eu
cd "$(dirname "$0")"
(cd helper && CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -mod=vendor -buildvcs=false -trimpath -ldflags='-s -w' -o ../root/usr/share/esim801/download .)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
chmod 755 root/usr/libexec/rpcd/esim801 control/preinst control/postinst control/postrm
printf '2.0\n' > "$tmp/debian-binary"
for i in control root; do
 name=control
 [ "$i" != root ] || name=data
 tar --format=gnu --owner=0 --group=0 --numeric-owner --mtime=@1700000000 --sort=name -C "$i" -cf - . | gzip -n >"$tmp/$name.tar.gz"
done
tar --format=gnu --owner=0 --group=0 --numeric-owner --mtime=@1700000000 -C "$tmp" -cf - ./debian-binary ./control.tar.gz ./data.tar.gz | gzip -n > luci-app-esim_0.2.3-1_aarch64_generic.ipk
tar xOfz luci-app-esim_0.2.3-1_aarch64_generic.ipk ./data.tar.gz | tar tvzf -
sha256sum luci-app-esim_0.2.3-1_aarch64_generic.ipk
