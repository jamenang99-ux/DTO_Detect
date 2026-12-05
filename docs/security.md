# Security Checklist

## 1. Data Encryption

- [x] **In Transit:** All API calls use HTTPS/TLS 1.2+
- [x] **At Rest:** Files encrypted with AES-256 in temporary storage
- [x] **Database:** PostgreSQL with SSL connections
- [x] **API Keys:** Stored in environment variables, not in code
- [x] **VirusTotal API:** API key sent in `x-apikey` header

## 2. File Lifecycle Security

- [x] **Download:** File downloaded to encrypted temp storage
- [x] **Hash:** SHA-256 hash computed immediately
- [x] **Sandbox:** File sent to isolated Docker container
- [x] **Scan:** Multi-engine scan runs in sandbox
- [x] **Delete:** File deleted from storage after scan completes
- [x] **Verify:** Verify file deletion via checksum comparison
- [ ] **Secure Delete:** Consider `srm` or multiple overwrite for sensitive files
- [ ] **Encryption Key Rotation:** Rotate AES-256 keys periodically

## 3. Rate Limiting & Protection

- [x] **Per-user rate limiting:** Enforced via Redis
- [x] **Per-plan limits:** Free = 50/mo, Personal = 500/mo, Team = 2,500/mo, Business = 20,000+/mo
- [x] **Per-request timeout:** Max 30 seconds per scan
- [x] **Max file size:** 50 MB
- [x] **DDoS protection:** Cloudflare in front of API
- [x] **Webhook secret:** X-Telegram-Bot-Api-Secret-Token validated

## 4. Sandbox Security

- [x] **Isolation:** Docker containers with no host network access
- [x] **Resource limits:** CPU, memory, disk limits per container
- [x] **Temp filesystem:** /tmp is ephemeral
- [x] **Auto-cleanup:** Containers destroyed after scan completes
- [x] **YARA rules:** Custom malware detection rules loaded
- [ ] **Seccomp profile:** Restrict syscalls to minimize attack surface
- [ ] **Network policy:** Sandbox can only reach specific IPs
- [ ] **File system watch:** Monitor for suspicious file creation

## 5. API Security

- [x] **Authentication:** Telegram OAuth for dashboard
- [x] **Authorization:** Plan-based access control
- [x] **Input validation:** URL, domain, file type validation
- [x] **SQL injection protection:** ORM parameterized queries
- [x] **XSS protection:** Dashboard sanitizes inputs
- [ ] **CSRF protection:** Dashboard has CSRF tokens
- [ ] **CORS:** Dashboard restricts allowed origins
- [ ] **API versioning:** v1 prefix prevents breaking changes

## 6. Database Security

- [x] **PostgreSQL:** Primary database
- [x] **SSL connections:** Database uses SSL
- [x] **Least privilege:** App uses minimal DB permissions
- [x] **Backups:** Daily automated backups
- [x] **Encryption at rest:** PostgreSQL tablespace encryption
- [ ] **Row-level security:** For multi-tenant data
- [ ] **Audit logging:** Track data access and modifications
- [ ] **Data purge:** Automatic deletion of old scan records

## 7. Third-Party Services

- [x] **VirusTotal:** API key secured, rate-limited
- [x] **Stripe:** Webhook signature verified
- [x] **Cloudflare:** CDN + DDoS protection
- [ ] **Email service:** SendGrid API key secured
- [ ] **WHOIS API:** Rate-limited

## 8. Bot Security

- [x] **Bot token:** Stored in environment variable
- [x] **Command whitelist:** Only registered commands accepted
- [x] **Inline query limit:** Max 50 queries per minute per user
- [x] **Chat Automation limit:** Only subscribed chats processed
- [x] **Admin commands:** /admin, /stats restricted to admin users
- [ ] **Bot re-registration protection:** Token change detection
- [ ] **Webhook URL rotation:** Periodic URL updates

## 9. Privacy Compliance

- [x] **Privacy Policy:** Published at komnot.org/privacy-policy
- [x] **Terms of Service:** Published at komnot.org/terms-and-conditions
- [x] **Data minimization:** Only essential data collected
- [x] **No message text stored:** Only links and file hashes
- [x] **No personal data sold:** Confirmed in privacy policy
- [x] **Right to deletion:** Users can email to request deletion
- [ ] **Data Processing Agreement:** Available for Business customers
- [ ] **GDPR compliance:** For European users
- [ ] **CCPA compliance:** For California users

## 10. Monitoring & Alerts

- [ ] **Uptime monitoring:** Pingdom or UptimeRobot
- [ ] **Error logging:** Sentry or equivalent
- [ ] **Scan success rate:** Alert if >5% scans fail
- [ ] **API latency:** Alert if average >1 second
- [ ] **Storage usage:** Alert when >80% full
- [ ] **Database connections:** Alert when >80% pool exhausted
- [ ] **Scan volume spikes:** Alert when 2x normal volume
- [ ] **New scam detection:** Alert when >10 scans same domain in 1 hour

## 11. Deployment Security

- [x] **Docker:** Containerized deployment
- [x] **Docker Compose:** Multi-service orchestration
- [x] **CI/CD:** GitHub Actions for automated testing and deployment
- [x] **Environment separation:** Dev, staging, prod environments
- [x] **Secrets management:** Environment variables, no hardcoded secrets
- [ ] **Infrastructure as code:** Terraform or Pulumi
- [ ] **Security scanning:** Trivy or Snyk for container scanning
- [ ] **Dependency updates:** Dependabot for automatic updates

## 12. Backup & Recovery

- [ ] **Daily backups:** Automated PostgreSQL backups
- [ ] **Backup retention:** 30 days minimum
- [ ] **Backup encryption:** Backups encrypted at rest
- [ ] **Recovery testing:** Quarterly restore tests
- [ ] **Disaster recovery:** RTO < 4 hours, RPO < 1 hour
- [ ] **Multi-region:** For Business customers (optional)
