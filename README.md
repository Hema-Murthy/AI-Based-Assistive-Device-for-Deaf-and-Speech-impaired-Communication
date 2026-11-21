# AI-Based Assistive Device for Deaf and Speech-Impaired Communication

An end-to-end assistive technology platform designed to bridge communication barriers and improve personal safety for individuals with hearing and speech impairments. 

The project features a dedicated **embedded hardware system** (Raspberry Pi 3B+), a modern **Flask Web Application**, and a **Tkinter Desktop GUI**.

---

## 📐 System Architecture & Data Flow

![System Architecture Block Diagram](docs/images/system_architecture_block_diagram.jpg)

The platform is designed around three distinct real-time operational paths:

1. **Path 1 — AI Sound Recognition (For Hearing Impaired / Deaf)**:
   - **Input:** Ambient audio captured via USB Microphone (Door knock, fire alarm, baby crying, vehicle horn, siren, etc.).
   - **Processing:** Edge-deployed Convolutional Neural Network (CNN) model performing sliding-window Log-Mel Spectrogram inference.
   - **Output:** 
     - Real-time visual display with detected sound class, animated symbol/GIF, confidence score, and history log on the **7-inch HDMI Touchscreen LCD**.
     - Physical tactile alert via **Coin-type Vibration Motor** (providing immediate haptic awareness for deaf users).

2. **Path 2 — Speech Recognition & Two-Way Communication**:
   - **Speech-to-Text (STT):** Spoken words from hearing individuals are captured by the microphone, transcribed via speech recognition API, and displayed on the 7-inch LCD screen so deaf users can read in real time.
   - **Text-to-Speech (TTS):** Speech-impaired/mute users type messages on the touchscreen virtual keyboard; the text is synthesized into natural audible speech and vocalized through the **Bluetooth Speaker**.

3. **Path 3 — Emergency Alert & Location Tracking**:
   - **Trigger:** Manual hardware SOS trigger via **4-pin Tactile Push Button**.
   - **Location Sensing:** **NEO-M8N GPS Module** retrieves real-time geographical coordinates.
   - **Notification:** Automated emergency distress alert with Google Maps coordinates transmitted to emergency contacts/guardians via **Telegram API**.

---

## 🔌 Hardware Prototype & Embedded Implementation

![Hardware Prototype Setup](docs/images/hardware_prototype.jpg)

### Bill of Materials (BOM)

| Component | Specification / Function |
| :--- | :--- |
| **Central Controller** | **Raspberry Pi 3B+ (1GB RAM)** running Linux OS & AI inference engine |
| **Visual Interface** | **7-inch HDMI Capacitive Touch Screen LCD** (800x480 resolution) |
| **Audio Input** | **USB Plug-and-Play Microphone** for ambient audio & human voice |
| **Audio Output** | **Compact Bluetooth Speaker** for Text-to-Speech playback |
| **Haptic Feedback** | **Coin-Type Vibration Motor** & **5V DC Relay Coil** for deaf tactile alerts |
| **Emergency Trigger** | **4-Pin Tactile Push Button** for one-touch SOS activation |
| **Geolocation Module** | **NEO-M8N GPS Module** with ceramic antenna |
| **Audible Alarm** | **3.3V Piezo Buzzer** for local panic sound emission |
| **Power Supply** | **3.7V Li-ion Rechargeable Battery / Power Bank** |

---

## 🚀 Software Implementations

### 1. Web Application (Flask Edition)
A modern, responsive web application supporting:
- Browser-based microphone recording with Web Audio API.
- Live client-side speech transcription using the Web Speech API.
- Cloud Text-to-Speech synthesis (gTTS) with instant in-browser MP3 playback.
- User authentication and persistent SQLite activity history.

### 2. Desktop Application (Tkinter Edition)
Standalone desktop client for local offline usage:
- Real-time audio recording via Python `sounddevice`.
- Local audio playback using `pygame.mixer`.
- Direct integration with local system hardware.

---

## 📂 Project Structure

```text
DEAF_MAJOR PROJECT/
├── docs/
│   └── images/                      # Architecture diagrams and hardware photos
│       ├── system_architecture_block_diagram.jpg
│       └── hardware_prototype.jpg
│
├── Deaf_and_dumb_flask (1)/         # Flask Web Application Edition
│   └── Deaf_and_dumb_flask/
│       ├── app.py                   # Flask server and REST API endpoints
│       ├── config.py                # Configuration and hyperparameter mappings
│       ├── database.py              # SQLite user auth and history management
│       ├── templates/               # Responsive HTML5 web templates
│       ├── static/                  # CSS stylesheets, JavaScript, and alert GIFs
│       ├── utils/                   # Audio classifier & TTS synthesis engines
│       ├── blind_assist_outputs/    # Trained CNN model (.h5) & evaluation curves
│       └── requirements.txt         # Web app dependencies
│
├── Deaf_and_dumb_tkinter (1)/       # Tkinter Desktop Application Edition
│   └── Deaf_and_dumb_tkinter/
│       └── project_code/
│           ├── main.py              # Desktop application entry point
│           ├── pages/               # Tkinter GUI page views
│           ├── utils/               # STT, TTS, and AudioClassifier engines
│           └── assets/              # Icons, alert GIFs, and media assets
│
└── .gitignore                       # Clean Git tracking configuration
```

---

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.9+
- A working microphone and speaker setup

### 1. Running the Flask Web Edition
```bash
cd "Deaf_and_dumb_flask (1)/Deaf_and_dumb_flask"
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
python app.py
```
Open **http://127.0.0.1:5000** in Google Chrome for full Web Speech and Web Audio API support.

### 2. Running the Tkinter Desktop Edition
```bash
cd "Deaf_and_dumb_tkinter (1)/Deaf_and_dumb_tkinter/project_code"
python -m venv venv
# On Windows:
venv\Scripts\activate

pip install -r requirements.txt
python main.py
```

---

## 🧠 Model Architecture & Signal Processing
- **Audio Preprocessing:** 22.05 kHz sampling rate, 3.0s window duration with 1.5s sliding step, peak amplitude normalization.
- **Feature Extraction:** 64-band Log-Mel Spectrogram using FFT window size of 1024 and hop length of 512.
- **Classifier:** 2D Convolutional Neural Network (CNN) trained with categorical cross-entropy and Adam optimizer over 9 environmental sound classes.

---

## 👩‍💻 Author & Project Lead
- **Hema Murthy**

---

## 📜 License
This project is developed for educational and academic research purposes.
