# FITOVA AI: Security, Privacy and Threat Model

Status: Draft v0.1. Not legal advice: a Data Protection Impact Assessment (DPIA) and jurisdiction-specific legal review
are required before any production processing.

## 1. Data classification

| Class | Examples | Handling |
|---|---|---|
| **S1 Highly sensitive** | Body videos, frames, silhouettes/masks, 3D body models | Encrypted at rest (SSE-KMS, per-environment keys); short retention; never in logs or analytics; access only via signed URLs scoped to the owner or the authorised tailor |
| **S2 Sensitive** | Body measurements, calibration values, fit preferences | Encrypted at rest; tenant-isolated; access-audited |
| **S3 Personal** | Names, contacts, orders | Standard personal-data controls |
| **S4 Operational** | Anonymised quality stats, error codes | May feed analytics after aggregation |

Body imagery and measurements are treated as sensitive personal data in every market. They are not used to identify
anyone, but they can reveal health-related information, and some laws classify body images as biometric or sensitive.

## 2. Privacy commitments (product requirements)

1. **Explicit informed consent** before capture: versioned consent text, adult confirmation, purpose list. The API
   rejects scan creation without it (implemented).
2. **Separate, explicit opt-in** for using scans for model training. Default off (implemented as a separate field).
3. **Consent revocation**: stops processing and sharing. Uploads are refused after revocation (implemented);
   downstream erasure workflow in M6.
4. **User-controlled deletion**: a customer can delete a scan, which deletes files and rows, while the audit log
   keeps identifiers only (implemented).
5. **Raw video retention**: deleted automatically after processing, default 72 h (configurable, disclosed in the
   privacy notice). A `delete_after` timestamp is stored per asset (implemented); the scheduled purge job lands in M3.
6. **On-device first**: the live assistant runs pose detection in the browser. Video leaves the device only on submit.
7. **No** facial recognition, identity inference, attractiveness scoring, body-shape labelling, sex/gender, ethnicity or
   health inference. The bust- or chest-based measurement profile is the customer's own choice. Faces may be blurred in stored derivatives (M3), and the 3D viewer uses neutral avatars without facial
   or intimate detail.
8. **Minimisation**: no clothing removal required; no intimate images accepted; capture instructions say so.
9. **Adults only** at launch.

## 3. Security controls

| Control | State |
|---|---|
| TLS 1.2+ everywhere, HSTS | Deployment (M8) |
| Encryption at rest (DB, object storage, backups) | Deployment (M8) |
| Authentication: OIDC, expiring access tokens, refresh rotation | **Dev stub only**; refused outside dev/test (implemented); real auth M6 |
| MFA for tailors, business admins, platform admins | M6 |
| RBAC + tenant isolation (404 on foreign resources) | Implemented for scan endpoints, tested |
| Secure invitation links (single-use, expiring, signed, bound to tenant) | M6 |
| Upload validation: magic bytes, size cap, hash, random storage keys | Implemented |
| Malware scanning of uploads (ClamAV or a vendor service) + transcoding in a sandbox | M6, **required before public uploads** |
| Idempotency keys | Implemented on scan creation |
| Rate limiting (per user, per IP, per API key) | M6 |
| Audit logging of access to S1/S2 data | Implemented for scan actions and measurement reads |
| Secrets in a managed vault; no secrets in repo | CI secret scanning M8 |
| Dependency and container scanning, SBOM | M8 |
| Backups (encrypted, PITR) and disaster recovery (RPO 1 h / RTO 4 h targets) | M8 |
| Admin analytics anonymised and aggregated | M8 |

## 4. Threat model (STRIDE, initial)

| Asset / flow | Threat | Mitigation |
|---|---|---|
| Customer video upload | Spoofing another customer's session | Auth + ownership check; scan IDs are random UUIDs; invitation tokens bound to customer |
| Signed URLs | Link leakage → body video exposure | Short expiry (≤ 10 min), single object, no listing, owner-scoped |
| Tailor portal | Cross-tenant data access (IDOR) | Tenant filters in every query; tests for 404 on foreign scans; later DB row-level security |
| Measurements | Tampering (tailor alters AI value silently) | Raw values immutable; corrections are separate audited rows with author and reason |
| Processing workers | Malicious video file (parser exploits) | Container sandbox, non-root, no network egress, resource limits, malware scan, FFmpeg patched |
| Audit log | Repudiation | Append-only store, write-only role; identifiers only |
| Analytics | Information disclosure via re-identification | Aggregate with k-anonymity thresholds; no S1 data |
| Model weights download | Supply-chain tampering | Pin hashes; mirror to our registry |
| API | DoS / scraping | Rate limits, quotas, WAF |
| Admin accounts | Privilege escalation | MFA, least privilege, break-glass procedure, admin action logging |
| Staff access | Insider browsing of scans | No standing access to S1; just-in-time access with ticket reference |

## 5. Regulatory assessment (to be completed by counsel)

| Regime | Relevance | Key obligations to plan for |
|---|---|---|
| **EU GDPR / UK GDPR** | EU/UK customers or tailors | Lawful basis (consent); Art. 9 analysis (we do not process for unique identification, but treat as special-category-equivalent); DPIA (Art. 35) likely required; data subject rights; processor agreements; international transfer safeguards (SCCs/IDTA) |
| **Malaysia PDPA 2010 (amended 2024)** | Malaysian users | Consent and notice; sensitive data rules; mandatory breach notification; DPO appointment; data portability; processor security obligations; revised cross-border transfer rules **[verify current guidelines]** |
| **Nigeria Data Protection Act 2023 (NDPC; GAID 2025)** | Nigerian users | Lawful basis; sensitive data (biometric/health) conditions; DPIA; registration if a "data controller of major importance"; breach notification; cross-border transfer adequacy **[verify]** |
| **Saudi PDPL / UAE PDPL** | GCC market (thobe, abaya, jubbah templates) | Consent, data localisation and transfer restrictions; registration requirements **[verify]** |
| **Consumer protection / advertising** | All | No accuracy claims without validation evidence |

## 6. Contacts

Privacy requests: privacy@fitovaai.com. Security reports: security@fitovaai.com (a `/.well-known/security.txt` on fitovaai.com and api.fitovaai.com is planned for M8).

## 7. Incident response

Severity levels, an on-call rota, a 24 h internal triage target, and regulator and customer notification timelines
(e.g. 72 h under GDPR, and as required by the PDPA and NDPA), with a post-incident review. The runbook lands in M8.
