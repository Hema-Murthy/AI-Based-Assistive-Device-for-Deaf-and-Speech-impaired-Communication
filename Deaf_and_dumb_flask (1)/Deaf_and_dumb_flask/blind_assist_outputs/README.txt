Put your trained model here:

  blind_assist_outputs/
    config.json       (same format as the desktop app used)
    <model_file>.h5    (whatever filename config.json["model_file"] points to)

The Flask app reads these the same way the old Tkinter app did
(see utils/audio_classifier.py). Until they're here, the app still
runs fully - the "Sound classification" tab just shows a banner and
stays disabled, while Text to Speech and Speech to Text work as normal.
