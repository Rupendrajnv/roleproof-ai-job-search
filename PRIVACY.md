# Privacy and data handling

RoleProof uses SQLite and JSON files on your own computer. Do not place these in a public repository. The `.gitignore` excludes default data, reports, private directories, common local configuration names, virtual environments, and SQLite files, but it is not a substitute for checking every staged file before committing.

## Network behavior

- Offline demo and JSON import require no network.
- Public employer board scanning sends board identifiers to the respective ATS APIs. The employer or provider may see your IP address, request headers and times. Candidate data is not included in those GET requests.
- If you explicitly opt in to a local model, the job description and matching confirmed evidence are sent to your configured loopback endpoint. Remote endpoints and HTTP redirects are rejected. Independently verify whether your local model service forwards requests to third parties.
- Clicking external links in the dashboard opens the original site in your browser.
- No telemetry, analytics service, email sending, external profile uploads, or employer submissions are implemented.

Data is not encrypted at rest. Use OS-level disk protection and suitable file permissions. If you delete the local database, profile, reports and exports, make sure you also consider any backups.

Never commit real résumés, private email addresses, application history, API credentials or private portfolio files to the public repository.
