from flask import Flask, Response, request, jsonify
from flask_cors import CORS
import requests
import os
import logging

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

API_URL = "https://shahab.tbtb.ir/public/map/v2/GetOutagesListByLatAndLong"
PORT = int(os.getenv("PORT", 5000))


@app.route("/outages", methods=["POST"])
def get_outages():
    """
    Get power outages - only needs arcaptcha cookie and verification token!

    POST body: {
        "lat": "35.123",
        "lon": "51.456",
        "arcaptcha": "cookie_value",
        "requestverificationtoken": "token_value"
    }
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "JSON body required"}), 400

        lat = request.args.get("lat")
        lon = request.args.get("lon")
        print(lat, lon)
        arcaptcha = data.get("arcaptcha")
        verification_token = data.get("requestverificationtoken", "")

        if not lat or not lon:
            return jsonify({"error": "lat and lon required"}), 400

        if not arcaptcha:
            return jsonify({"error": "arcaptcha cookie required"}), 400

        # Validate coordinates
        try:
            float(lat)
            float(lon)
        except ValueError:
            return jsonify({"error": "lat and lon must be valid numbers"}), 400

        # Build request headers
        headers = {
            "accept": "*/*",
            "accept-language": "en-US,en;q=0.9",
            "cache-control": "no-cache",
            "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
            "origin": "https://shahab.tbtb.ir",
            "pragma": "no-cache",
            "referer": "https://shahab.tbtb.ir/public/map/index",
            "user-agent": "Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Mobile Safari/537.36",
            "x-requested-with": "XMLHttpRequest",
        }

        # Add verification token if provided
        if verification_token:
            headers["requestverificationtoken"] = verification_token

        # Prepare cookies and form data
        cookies = {"arcaptcha": arcaptcha}
        form_data = f"Latitude={lat}&Longitude={lon}"

        logger.info(f"Making request for coordinates: lat={lat}, lon={lon}")
        logger.info(f"Using arcaptcha: {arcaptcha[:20]}...")
        logger.info(f"Verification token: {'Yes' if verification_token else 'No'}")

        # Make the API request
        response = requests.post(
            API_URL, headers=headers, cookies=cookies, data=form_data, timeout=30
        )

        logger.info(f"Response status: {response.status_code}")

        if response.headers.get("content-type") == "text/html":
            return (
                jsonify(
                    {
                        "error": "Request failed",
                        "status_code": 401,
                        "suggestion": "Invalid or expired arcaptcha / verification token. visit / to learn more",
                    }
                ),
                response.status_code,
            )

        if response.status_code == 200:
            try:
                return response.json()
            except ValueError:
                return {
                    "raw_response": response.text[:1000],
                    "content_type": response.headers.get("content-type"),
                    "note": "Response was not valid JSON",
                }
        else:
            return (
                jsonify(
                    {
                        "error": "API request failed",
                        "status_code": response.status_code,
                        "message": response.text[:500],
                        "suggestion": "arcaptcha cookie or verification token might be expired",
                    }
                ),
                response.status_code,
            )

    except Exception as e:
        logger.error(f"Error: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


@app.route("/")
def home():

    shitty_guide = """{
  "message": "Power Outage API",
  "description": "Only needs arcaptcha cookie and verification token!",
  "bookmarklet": "(() => { const cookies = Object.fromEntries(document.cookie.split('; ').map(c => c.split('='))); const token = document.querySelector('input[name="__RequestVerificationToken"]')?.value || document.querySelector('[name*="RequestVerificationToken"]')?.value || 'Check network tab for requestverificationtoken header'; const result = { arcaptcha: cookies.arcaptcha, requestverificationtoken: token }; console.log('=== COPY THIS JSON ==='); console.log(JSON.stringify(result, null, 2)); console.log('=== END JSON ==='); return result; })()",
  "how_to_use": [
    "1. Go to https://shahab.tbtb.ir/public/map/index",
    "2. Open Chrome DevTools (F12) → Console",
    "3. Paste the bookmarklet command above and press Enter",
    "4. Copy the JSON, change lat/lon values, send to POST /outages"
  ],
  "request_format": {
    "endpoint": "POST /outages",
    "body": {
      "lat": "35.737911074008",
      "lon": "51.294700656767155",
      "arcaptcha": "from_console_command",
      "requestverificationtoken": "from_console_command"
    }
  },
  "example_response": [
    {
      "billId": "9653505804127",
      "latitude": 35.75878319596661,
      "longitude": 51.36180495377631,
      "address": "",
      "outages": [
        {
          "outageNumber": 206503,
          "consumerOutageReason": "مدیریت انرژی",
          "outageDateTime": "1404/05/13 11:00",
          "outageDate": "1404/05/13",
          "outageDay": "دوشنبه",
          "outageTime": "11:00",
          "persianApproximateConnecTime": "1404/05/13 13:00",
          "isFutureOutage": true
        }
      ]
    }
  ]
}
"""

    return Response(shitty_guide, mimetype="text/json")


if __name__ == "__main__":
    logger.info(f"Starting super simple API on port {PORT}")
    app.run(host="0.0.0.0", port=PORT)
