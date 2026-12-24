lk agent update-secrets --secrets "LOGS_ENABLE_GCP=1" --secrets "GOOGLE_CLOUD_PROJECT=your-project-id" --secrets "GOOGLE_APPLICATION_CREDENTIALS=/etc/secrets/google-application-credentials.json" --secret-mount ./google-application-credentials.json

