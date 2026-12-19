# Security and privacy

* Camera frames are decoded in memory, converted to landmarks, and discarded
  after the session window. No video is uploaded to storage or committed.
* Translation history stores **text only**, and only when the user sets
  `save_history: true`. History queries are filtered by authenticated UID.
* Firebase ID tokens are verified server-side. Without Firebase configuration
  the API returns 503/401 and does not create anonymous identities.
* Use HTTPS/WSS in deployment; never send tokens over plain HTTP outside local
  development.
* Secrets come from environment variables and are never logged.
* Do not commit checkpoints, dataset downloads or service-account keys whose
  licence/terms prohibit redistribution.
* Users must grant camera permission explicitly; denial is handled in both
  clients without falling back to synthetic video.
