---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-22
status: needs-review
risk_status: mitigating
severity: medium
owner: "@avila-labs-dev/platform"
tags: [risk, lambda, cold-start, login, bff, latency]
related_docs:
  [
    risks/README.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    patterns/lambda-function-granularity.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
  ]
---

# The login path crosses up to seven cold Lambda functions

> `status` is `needs-review`: AI-drafted from the code on 2026-11-16 (`cdk-bff-subscriptions` `main` at
> `d72f20e`, `cdk-modulith-core` at `8c8d45d`); awaiting a named human's curation (ADR-015). Durations
> were not measured.

**Status on 2026-11-20: mitigating.** AVL-10 (`#19`) merged the five `/auth/*` functions into one, AVL-16 (`#23`) removed the synchronous call to the modulith's `create_identity`, and AVL-19 (`#21`) halved the artifact (25 MB to 12 MB zipped) with precompiled bytecode and the runtime's `boto3`. A cold sign-in now crosses the `auth` function and the authorizer. The baseline measured before AVL-10 was about 14.3 s for a cold login across five hops, most of it in the first invocation and the time before init rather than in Init Duration; the after numbers of AVL-19 were not recorded on `main` when this was written. The modulith is still not traced.

**Status on 2026-11-22: mitigating.** AVL-17 took `get_identity` off the path: `GET /v1/identities/me` is served by the `auth` function, already warm from the callback. It also makes the first revalidation in each authorizer container import `jwt` and download the JWKS, which `PyJWKClient` then caches for five minutes; the callback's JWKS client still uses the 30-second default timeout. AVL-25 put the modulith's person function on the first page: the onboarding asks `GET /v1/people/me`, twice per entry (the redirecting page and the step's page), and its pull request measured 3.6 s for the first call after idle, the cold start of the person function and the authorizer. A cold sign-up therefore crosses the `auth` function, the authorizer and the person function.

After a few idle minutes, a login cold-starts one function per step, because `cdk-bff-subscriptions`
deploys one function per use case.

- **The functions.** `login`, `callback`, `session`, `refresh`, `logout` and the session authorizer
  (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_stack.py`).
- **The shared artifact.** All six come from one shared 26 MB zip that bundles `botocore` (25 MB
  unpacked) and `cryptography` (14 MB), so splitting them does not even make the packages smaller.
- **What the callback does on a cold start, in sequence**
  ([`callback_function.py` as it was at `bb0a50f`](https://github.com/avila-labs-dev/cdk-bff-subscriptions/blob/bb0a50face0b02a1f2a09458b87b0dc2f6df8e69/src/bff_subscriptions/lambdas/callback_function.py), removed by AVL-10):
  - two Secrets Manager reads;
  - the Cognito token exchange;
  - a JWKS download;
  - a read of the identity;
  - on a first login only, a synchronous invocation of `create_identity` in `cdk-modulith-core`, which is
    another cold function;
  - a KMS `Encrypt`;
  - the session write.
- **After the callback.** The page then reaches `GET /auth/session`, the session authorizer and
  `get_identity`, each cold.

The journey also includes the Next.js server's own cold start on Amplify.

- **Risk:** Sign-in, the first impression of the product, takes several seconds after idle, and it gets
  worse as use cases are added.
- **Impact:** Abandoned sign-ins and a slow first page, worst exactly when traffic is low.
- **Mitigation / owner:** Owner: whoever owns `cdk-bff-subscriptions`.
  1. Measure `Init Duration` first (query in
     [`patterns/lambda-function-granularity.md`](../patterns/lambda-function-granularity.md)).
  2. Merge `/auth/*` into one `auth` function and keep the authorizer apart
     ([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision
     6a, agreed 2026-11-16).
  3. Remove the synchronous `create_identity` call
     ([`risks/identity-ownership-crosses-repositories.md`](identity-ownership-crosses-repositories.md)).
  4. Ship precompiled bytecode and decide whether to bundle `boto3`.
  5. Read both secrets in one call, or through the Lambda _Parameters and Secrets_ extension.
  6. Consider skipping the JWKS download. OIDC Core 1.0 §3.1.3.7 allows TLS server validation to replace
     the signature check for an ID token received directly from the token endpoint; `iss`, `aud` and
     `exp` are still checked.
  7. SnapStart only if the numbers still require it.
