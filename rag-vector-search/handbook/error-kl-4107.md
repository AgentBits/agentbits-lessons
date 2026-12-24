title: Error KL-4107
policy: error-kl-4107
year: 2026
access: everyone

KL-4107 is an error code in the sync service. The error means two jobs hold
the same lock. Fix the error by stopping the older job, then restart the sync
service.
