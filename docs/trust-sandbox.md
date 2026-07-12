# Trust Sandbox

Local trust sandbox states are illustrative development states only. They are not the production trust registry model and must not be treated as portable institutional trust semantics.

## Allowed sandbox statuses

* SELF_ASSERTED
* TRUSTED
* UNKNOWN
* EXPIRED
* REVOKED
* UNAVAILABLE

## Production boundary

The sandbox may simulate:
* local signer identity
* local trust bundle
* expiry
* revocation
* unknown signer
* unavailable resolver

The sandbox must not claim to simulate:
* real registry inclusion
* real institutional trust
* production credential lifecycle
* legally meaningful revocation
* insurer/bank acceptance
