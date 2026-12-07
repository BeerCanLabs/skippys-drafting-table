# Agent Factory production network

Verified read-only from AWS account `566332862296`, region `us-east-1`, ECS cluster `factory-prod`, on **2026-12-06 evening America/Phoenix**. This page is the network view for the factory VPC: subnets, route tables, security groups, the load balancer, NAT (there is none), and the three public hosts `auth.`, `api.`, and `factory.dalesackrider.com`.

Rendered diagram: [factory-prod-network.png](diagrams/factory-prod-network.png) ([SVG](diagrams/factory-prod-network.svg), [Graphviz source](diagrams/factory-prod-network.dot), [renderer](diagrams/render_factory_prod_network.py)). Browseable page: [diagrams/factory-prod-network.html](diagrams/factory-prod-network.html).

## How traffic moves

Users reach `auth.dalesackrider.com`, `api.dalesackrider.com`, and `factory.dalesackrider.com` through Cloudflare. The internet-facing ALB `factory-prod` accepts TCP 80 and 443 only from Cloudflare’s published IPv4 ranges, redirects HTTP to HTTPS, and host-rule priority 12 forwards all three names to the console service on port 3000. The console proxies login, OIDC, `/api/v1`, and `/mcp` to the control plane at `control-plane.factory.internal:8088`.

The four factory subnets sit in `vpc-0da08e9cf1d484b35` (`10.42.0.0/16`). The two service subnets route `0.0.0.0/0` to an Internet Gateway; there is **no NAT gateway**. Running console and control-plane tasks live in those public subnets with `assignPublicIp=ENABLED`. The two agent subnets use route table `factory-prod-agents-no-egress` (local VPC plus an S3 gateway endpoint only), so agent tasks have no path to the internet and no NAT hide.

## Subnets and routes

| Subnet | AZ | CIDR | ID | Route table | Notes |
|---|---|---|---|---|---|
| factory-prod-service-0 | us-east-1a | 10.42.0.0/24 | subnet-0ce818c09382bef3e | `0.0.0.0/0` → IGW `igw-0bc8102065b3a100b` | Public service tier. ALB ENI and the running console task. `MapPublicIpOnLaunch=false`; ECS still assigns a public IPv4. |
| factory-prod-service-1 | us-east-1b | 10.42.1.0/24 | subnet-0afdceb9e1326d74f | same IGW default route | Public service tier. ALB ENI and the running control-plane task. |
| factory-prod-agents-0 | us-east-1a | 10.42.10.0/24 | subnet-02ae265d3da89fd49 | `factory-prod-agents-no-egress`: local `10.42.0.0/16` plus S3 prefix list `pl-63a5400a` → gateway endpoint `vpce-0be8c05c678a1ab36` | Private. No IGW, no NAT. Interface endpoints for ECR, Secrets Manager, CloudWatch Logs, and Bedrock Runtime. No agent tasks running at this snapshot. |
| factory-prod-agents-1 | us-east-1b | 10.42.11.0/24 | subnet-0ed9ccfc82d9a4e30 | same no-egress table | Private HA pair of the same endpoints. |

The default VPC `172.31.0.0/16` exists in the account and is unused by the factory (not drawn). The default NACL on factory-prod allows all traffic; there are no VPC flow logs.

## Security groups and key flows

| Security group | ID | Key rules |
|---|---|---|
| factory-prod-alb | sg-09d34e87b0616dbf6 | Inbound TCP 80 and 443 from Cloudflare’s official IPv4 list (15 CIDRs, confirmed against `https://www.cloudflare.com/ips-v4`). No IPv6. Egress all. |
| factory-prod-control-plane | sg-03ae7eb022cb95a13 | Shared by the console and the control plane. Inbound 3000, 3001, 8088, and 8089 from the ALB SG (and 8088 also from the agent, egress-gatekeeper, and ingress-gatekeeper SGs). Egress all. |
| factory-prod-agents | sg-0358084eadfbde755 | No inbound rules. Egress only to control-plane :8088, gatekeeper-egress :8081, VPC endpoints :443, the S3 prefix list, VPC DNS `10.42.0.2:53`, and ECS task metadata `169.254.170.2:80`. |
| factory-prod-endpoints | sg-0723824b3c55eaff3 | Inbound TCP 443 from `10.42.0.0/16` (the whole factory VPC). |

| Flow | Ports | Path |
|---|---|---|
| Public ingress | TCP 80, 443 | User → Cloudflare → IGW → ALB (`factory-prod-alb`) |
| auth / api / factory | TCP 443 → 3000 | ALB HTTPS host-rule priority 12 → console |
| Console to control plane | TCP 8088 | `http://control-plane.factory.internal:8088` |
| Agent tasks (when running) | TCP 8088, 8081, 443, 53, 80 | Private subnets → control plane, egress gatekeeper, VPC endpoints, S3, DNS, task metadata |

The ALB has no AWS WAF association. Other factory security groups (gatekeeper-egress, gatekeeper-ingress, EFS, Closing Climb) exist in the VPC and are omitted from this focused view.

## Unverified and notable

- **Unverified:** public DNS for the three hosts (this AWS account has only the private zone `factory.internal`; origin records were not read from Cloudflare). Cloudflare Access policies were not read.
- **No NAT gateway.** Service-tier internet egress uses the IGW and public IPv4 addresses on the tasks. Agent subnets have no default route at all.
- Console and control-plane tasks run in the public service subnets with public IPs. Inbound is limited by security groups, but that is a larger exposure than the isolated agent subnets.
- `factory-dashboard.dalesackrider.com` is a legacy ALB alias (priority 10, also to the console) and is still `FACTORY_LOGIN_BASE_URL`. It is not one of the three front-door hosts this diagram emphasizes.
