# Authenticate users with OpenID Connect

- Status: accepted
- Deciders: platform team
- Date: 2026-11-13

## Context and Problem Statement

Shop staff and buyers need sign-in, and shops may later bring their own identity provider.

## Decision Drivers

- Standard protocol and library support
- Support for single sign-on later

## Considered Options

- OpenID Connect with a hosted identity provider
- Self-built password and session login

## Decision Outcome

Chosen option: "OpenID Connect with a hosted identity provider", because it avoids owning password storage and supports single sign-on.

### Positive Consequences

- No password database to protect.

### Negative Consequences

- Dependency on the provider's availability; cached sessions must cover short outages.

## Pros and Cons of the Options

### OpenID Connect with a hosted identity provider

- Good, because the provider handles credentials and multi-factor sign-in.
- Bad, because it adds an external dependency and a monthly cost.

### Self-built password and session login

- Good, because there is no external dependency.
- Bad, because the team owns every credential-handling risk.
