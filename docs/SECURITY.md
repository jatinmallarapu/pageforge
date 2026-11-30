# Execution boundaries

Generated code is untrusted. The default local path accepts only the repository's trusted fixture provider. Live providers are blocked unless explicitly enabled and require the Docker file-queue mode. The Python worker holds provider credentials; the browser container does not. A whitelist controls the child environment for local Node helpers. Secrets are never passed through command-line interpolation or included in report schemas.

The browser service has `network_mode: none`, a read-only root filesystem, no Linux capabilities, no privilege escalation, non-root execution, PID/CPU/memory limits and a writable artifact volume. Browser request routing also blocks nonlocal network fetches. Only a generated App.tsx and a fixed Vite entry/template are written; no model-controlled npm installation or Vite configuration is accepted. The patcher accepts a small declarative operation set and verifies the source hash.

These defenses reduce exposure; they are not a hardened arbitrary-code execution service. Jobs share an artifact volume and browser process. A malicious job might interfere with another job or consume its resources. Chromium runs without its own OS sandbox in the restricted container, so the container boundary is critical. No tenant isolation, authentication, quotas, billing cap, policy attestation or security audit is claimed.

For a hosted deployment, use a separate disposable VM/container filesystem and browser process per job, authenticated queue submissions, scoped artifact URLs, hard runtime billing limits and a credential broker. Keep human review for unsupported repair classes, subjective brand quality and potentially misleading claims. A browser pass is a software contract result, not a legal or security approval.
