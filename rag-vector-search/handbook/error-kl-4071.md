title: Error KL-4071
policy: error-kl-4071
year: 2026
access: everyone

KL-4071 appears in the sync service. It means the signing certificate has
expired. Fix it by running the rotate-cert job, then restart the sync service.
