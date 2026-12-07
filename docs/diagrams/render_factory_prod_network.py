#!/usr/bin/env python3
"""Render a focused factory-prod network diagram (VPC, subnets, routes, SGs, ALB, NAT, auth/api/factory).

Verified read-only from AWS account 566332862296, us-east-1, on
2026-12-06 evening America/Phoenix.

    python3 render_factory_prod_network.py
"""

from __future__ import annotations

import html
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
FONT = "IBM Plex Sans, Source Sans Pro, DejaVu Sans, sans-serif"
MONO = "IBM Plex Mono, DejaVu Sans Mono, monospace"
W, H = 1600, 1180


def e(s: str) -> str:
    return html.escape(s, quote=True)


def rrect(x, y, w, h, r=10, fill="#fff", stroke="#64748b", sw=1.25):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" ry="{r}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
    )


def text(x, y, s, size=12, weight=400, fill="#0f172a", anchor="start", font=FONT):
    return (
        f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{e(s)}</text>'
    )


def lines(x, y, rows, size=11, leading=15, fill="#334155", weight=400, anchor="start"):
    out = []
    for i, row in enumerate(rows):
        out.append(text(x, y + i * leading, row, size=size, weight=weight, fill=fill, anchor=anchor))
    return "\n".join(out)


def marker(color: str) -> str:
    cid = color.lstrip("#")
    return (
        f'<marker id="a-{cid}" viewBox="0 0 10 10" refX="9" refY="5" '
        f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{color}"/></marker>'
    )


def path(d, color, sw=1.6, dashed=False, label=None, lx=None, ly=None, anchor="start"):
    dash = ' stroke-dasharray="5 3"' if dashed else ""
    out = (
        f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{dash} '
        f'marker-end="url(#a-{color.lstrip("#")})"/>'
    )
    if label and lx is not None:
        out += text(lx, ly, label, size=10, weight=500, fill=color, anchor=anchor)
    return out


def build() -> str:
    ING, BLUE, TEAL, GREEN, AMBER = "#c2410c", "#1d4ed8", "#0369a1", "#15803d", "#b45309"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        "<defs>",
        marker(ING), marker(BLUE), marker(TEAL), marker(GREEN), marker(AMBER),
        f"<style>text{{font-family:{FONT}}}</style>",
        "</defs>",
        rrect(0, 0, W, H, r=0, fill="#f5f7fa", stroke="none", sw=0),
        text(28, 36, "Agent Factory production network", 22, 650),
        text(28, 56, "AWS account 566332862296  ·  us-east-1  ·  cluster factory-prod  ·  verified read-only 2026-12-06 evening America/Phoenix", 12, 400, "#475569"),
    ]

    # Internet / edge
    parts += [
        rrect(20, 72, 1560, 150, r=12, fill="#eef2f7", stroke="#94a3b8", sw=1.4),
        text(36, 94, "Internet and edge", 13, 650, "#1e293b"),
        rrect(36, 108, 200, 98, r=8, fill="#e2e8f0", stroke="#64748b"),
        text(48, 130, "Users & operators", 13, 650),
        lines(48, 148, ["Browsers and Factory CLI", "hitting the three public", "factory hosts"], 11, 15),
        rrect(300, 108, 420, 98, r=8, fill="#ffedd5", stroke="#c2410c"),
        text(312, 130, "Cloudflare edge  (in front of the ALB)", 13, 650, "#9a3412"),
        lines(312, 148, [
            "ALB security group allows :80/:443 only from",
            "Cloudflare’s published IPv4 ranges (15 CIDRs).",
            "Public DNS records: unverified (not in this account).",
        ], 11, 15, "#9a3412"),
        rrect(800, 108, 360, 98, r=8, fill="#dbeafe", stroke="#1d4ed8"),
        text(812, 130, "Three public endpoints", 13, 650, "#1e3a8a"),
        lines(812, 148, [
            "auth.dalesackrider.com     login / OIDC",
            "api.dalesackrider.com      API / MCP neck",
            "factory.dalesackrider.com  console",
        ], 11, 15, "#1e3a8a"),
        rrect(1220, 108, 340, 98, r=8, fill="#fef08a", stroke="#a16207"),
        text(1232, 130, "Internet Gateway", 13, 650, "#713f12"),
        lines(1232, 148, [
            "igw-0bc8102065b3a100b",
            "No NAT gateway in this VPC.",
            "Public subnets route 0.0.0.0/0 here.",
        ], 11, 15, "#713f12"),
    ]

    # arrows: users -> CF -> hosts -> IGW (visual left-to-right)
    parts += [
        path("M 236 157 L 292 157", ING, label="HTTPS", lx=248, ly=148),
        path("M 720 157 L 792 157", ING, label="auth / api / factory", lx=724, ly=148),
        path("M 1160 157 L 1212 157", ING),
    ]

    # VPC
    parts += [
        rrect(20, 240, 1560, 880, r=14, fill="#eff6ff", stroke="#1d4ed8", sw=2),
        text(36, 264, "VPC  factory-prod    vpc-0da08e9cf1d484b35    10.42.0.0/16", 16, 650, "#1e3a8a"),
        text(36, 282, "DNS hostnames and resolution on  ·  default NACL allow-all  ·  no VPC flow logs  ·  private zone factory.internal", 11, 400, "#1e40af"),
    ]

    # Public tier
    parts += [
        rrect(36, 296, 1528, 470, r=12, fill="#fffbeb", stroke="#b45309", sw=1.5),
        text(52, 318, "Public service subnets  ·  route table: 0.0.0.0/0 → IGW  ·  MapPublicIpOnLaunch=false, ECS assignPublicIp=ENABLED", 12, 650, "#9a3412"),
    ]

    # ALB
    parts += [
        rrect(52, 332, 1496, 132, r=8, fill="#dbeafe", stroke="#1d4ed8", sw=1.5),
        text(68, 354, "ALB  factory-prod    internet-facing, IPv4 only    factory-prod-1179214206.us-east-1.elb.amazonaws.com", 13, 650, "#1e3a8a"),
        text(68, 372, "Subnets: service-0 and service-1    ·    SG factory-prod-alb    ·    no AWS WAF    ·    HTTP :80 redirects to HTTPS :443", 11, 400, "#1e40af"),
        text(68, 396, "HTTPS :443  host rule priority 12", 12, 650, "#1e3a8a"),
        text(68, 414, "auth.dalesackrider.com,  api.dalesackrider.com,  and  factory.dalesackrider.com   all forward to the console target group on :3000.", 12, 400, "#1e40af"),
        text(68, 432, "The console proxies login, OIDC, /api/v1 and /mcp to the control plane at control-plane.factory.internal:8088.  Cert: *.dalesackrider.com.", 11, 400, "#1e40af"),
        # IGW down into ALB
        path("M 1390 206 L 1390 240 L 1390 332", ING, label=":80 / :443  Cloudflare IPv4 only", lx=1400, ly=280),
    ]

    # Two public AZs
    parts += [
        rrect(52, 480, 728, 268, r=10, fill="#fef3c7", stroke="#d97706", sw=1.3),
        text(66, 500, "us-east-1a    factory-prod-service-0", 12, 650, "#78350f"),
        text(66, 516, "subnet-0ce818c09382bef3e    10.42.0.0/24", 11, 400, "#78350f", font=MONO),
        rrect(80, 528, 672, 100, r=8, fill="#fff", stroke="#64748b"),
        text(94, 550, "console  :165    10.42.0.106    :3000 / :3001", 13, 650),
        lines(94, 568, [
            "SG factory-prod-control-plane   ·   public IPv4 enabled",
            "Serves auth, api, and factory on the ALB rule above",
            "Not registered in Cloud Map",
        ], 11, 15),
        rrect(80, 640, 672, 92, r=8, fill="#fff", stroke="#64748b"),
        text(94, 662, "ALB ENI    10.42.0.46    public 52.2.245.152", 13, 650),
        lines(94, 680, ["SG factory-prod-alb", "One of two zonal addresses for the load balancer"], 11, 15),

        rrect(800, 480, 748, 268, r=10, fill="#fef3c7", stroke="#d97706", sw=1.3),
        text(814, 500, "us-east-1b    factory-prod-service-1", 12, 650, "#78350f"),
        text(814, 516, "subnet-0afdceb9e1326d74f    10.42.1.0/24", 11, 400, "#78350f", font=MONO),
        rrect(828, 528, 704, 100, r=8, fill="#fff", stroke="#64748b"),
        text(842, 550, "control-plane  :243    10.42.1.50    :8088 / :8089", 13, 650),
        lines(842, 568, [
            "SG factory-prod-control-plane   ·   public IPv4 enabled",
            "control-plane.factory.internal    (Cloud Map)",
            "Reached from the console, not directly from auth/api/factory",
        ], 11, 15),
        rrect(828, 640, 704, 92, r=8, fill="#fff", stroke="#64748b"),
        text(842, 662, "ALB ENI    10.42.1.232    public 100.60.159.75", 13, 650),
        lines(842, 680, ["SG factory-prod-alb", "Second zonal address"], 11, 15),
    ]

    # ALB to console, console to CP
    parts += [
        path("M 400 464 L 400 528", BLUE, label="prio 12  →  console :3000", lx=410, ly=500),
        path("M 752 578 L 828 578", TEAL, label="HTTP :8088  factory.internal", lx=756, ly=566),
    ]

    # Private tier
    parts += [
        rrect(36, 782, 1528, 320, r=12, fill="#ecfdf5", stroke="#047857", sw=1.5),
        text(52, 804, "Private agent subnets    route table factory-prod-agents-no-egress    local VPC + S3 gateway only    no IGW, no NAT", 12, 650, "#064e3b"),
        rrect(52, 818, 500, 268, r=10, fill="#d1fae5", stroke="#059669", sw=1.2),
        text(66, 838, "us-east-1a    factory-prod-agents-0", 12, 650, "#064e3b"),
        text(66, 854, "subnet-02ae265d3da89fd49    10.42.10.0/24", 11, 400, "#065f46", font=MONO),
        lines(66, 878, [
            "Interface VPC endpoints (SG factory-prod-endpoints,",
            "TCP 443 from 10.42.0.0/16, private DNS on):",
            "  ecr.api   ecr.dkr   secretsmanager",
            "  logs   bedrock-runtime",
            "No ECS tasks running here at this snapshot.",
            "Intended for on-demand agent tasks",
            "(assignPublicIp=false).",
        ], 11, 16, "#064e3b"),

        rrect(568, 818, 464, 268, r=10, fill="#d1fae5", stroke="#059669", sw=1.2),
        text(582, 838, "Route table and S3 gateway", 12, 650, "#064e3b"),
        lines(582, 862, [
            "rtb  factory-prod-agents-no-egress",
            "  10.42.0.0/16  →  local",
            "  pl-63a5400a (S3)  →  vpce-0be8c05c678a1ab36",
            "No default route, so no internet and no NAT.",
            "",
            "SG factory-prod-agents  has no inbound rules.",
            "Egress only to CP :8088, egress gatekeeper :8081,",
            "VPC endpoints :443, S3 prefix list, DNS :53,",
            "and ECS task metadata :80.",
        ], 11, 16, "#064e3b"),

        rrect(1048, 818, 500, 268, r=10, fill="#d1fae5", stroke="#059669", sw=1.2),
        text(1062, 838, "us-east-1b    factory-prod-agents-1", 12, 650, "#064e3b"),
        text(1062, 854, "subnet-0ed9ccfc82d9a4e30    10.42.11.0/24", 11, 400, "#065f46", font=MONO),
        lines(1062, 878, [
            "Same interface endpoints (HA pair).",
            "Same no-egress route table.",
            "Same agent security group.",
            "",
            "Only VPC endpoint ENIs live here now.",
            "Agent isolation is the route table plus",
            "the security group — not a NAT hide.",
        ], 11, 16, "#064e3b"),
    ]

    parts += [
        text(28, 1144, "Scope of this view: VPC, subnets, route tables, security groups, the load balancer, NAT (none), and the three public hosts auth., api., and factory.  Other factory services and off-VPC systems are omitted.", 11, 400, "#475569"),
        text(28, 1162, "Ingress is orange.  ALB host routing is blue.  East-west inside the VPC is teal.  The default VPC 172.31.0.0/16 exists in the account and is unused (not drawn).", 11, 400, "#475569"),
        "</svg>",
    ]
    return "\n".join(parts)


def main() -> int:
    svg_path = OUT / "factory-prod-network.svg"
    png_path = OUT / "factory-prod-network.png"
    svg_path.write_text(build(), encoding="utf-8")
    subprocess.check_call(["rsvg-convert", "-d", "144", "-p", "144", "-o", str(png_path), str(svg_path)])
    deliver = Path("/workspace/drafting-table/network.png")
    deliver.parent.mkdir(parents=True, exist_ok=True)
    deliver.write_bytes(png_path.read_bytes())
    print(f"wrote {svg_path} ({svg_path.stat().st_size} bytes)")
    print(f"wrote {png_path} ({png_path.stat().st_size} {__import__('PIL').Image.open(png_path).size if False else ''}bytes)")
    from PIL import Image
    im = Image.open(png_path)
    print(f"PNG {im.size[0]}x{im.size[1]}")
    print(f"wrote {deliver}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
