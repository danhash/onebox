from __future__ import annotations

import ipaddress
import re

from onebox.model import Field, Hit

_CIDR4 = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}/\d{1,2}$")
_CIDR6 = re.compile(r"^[0-9a-fA-F:]+/\d{1,3}$")
_MASK4 = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}\s+\d{1,3}(?:\.\d{1,3}){3}$")


def detect_cidr(text: str) -> Hit | None:
    s = text.strip()
    net: ipaddress.IPv4Network | ipaddress.IPv6Network | None = None
    if _CIDR4.match(s) or _CIDR6.match(s):
        try:
            net = ipaddress.ip_network(s, strict=False)
        except ValueError:
            return None
    elif _MASK4.match(s):
        ip_s, mask_s = s.split()
        try:
            mask = ipaddress.IPv4Address(mask_s)
            prefix = bin(int(mask)).count("1")
            net = ipaddress.IPv4Network(f"{ip_s}/{prefix}", strict=False)
        except ValueError:
            return None
    if net is None:
        return None

    fields = [
        Field("Network", str(net.network_address)),
        Field("Prefix", str(net.prefixlen), copy=False),
        Field("Netmask", str(net.netmask)),
        Field("Hostmask", str(net.hostmask)),
        Field("Num addresses", str(net.num_addresses), copy=False),
    ]
    if isinstance(net, ipaddress.IPv4Network):
        fields.insert(2, Field("Broadcast", str(net.broadcast_address)))
        if net.num_addresses >= 2:
            fields.append(Field("First host", str(net.network_address + 1)))
            fields.append(Field("Last host", str(net.broadcast_address - 1)))
        fields.append(Field("Wildcard", str(net.hostmask)))
    else:
        fields.append(Field("Last address", str(net.broadcast_address)))
    return Hit(
        kind="cidr",
        title="CIDR",
        confidence=0.96,
        copy=str(net.with_prefixlen),
        summary=str(net.with_prefixlen),
        fields=fields,
        extra={
            "version": net.version,
            "prefix": net.prefixlen,
            "num_addresses": net.num_addresses,
        },
    )
