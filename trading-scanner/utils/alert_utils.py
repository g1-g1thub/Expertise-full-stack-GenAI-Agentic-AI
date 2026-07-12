import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

SENDER = os.getenv("ALERT_EMAIL_SENDER")
PASSWORD = os.getenv("ALERT_EMAIL_PASSWORD")
RECEIVER = os.getenv("ALERT_EMAIL_RECEIVER")

def send_email_alert(setup):
    """Sends an email alert for a qualifying trade setup."""
    try:
        subject = f"🚨 {setup['confidence']} Setup: {setup['ticker']} {setup['direction']} | R:R {setup['rr']}:1"

        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">

        <h2 style="color: {'green' if setup['direction'] == 'LONG' else 'red'};">
            {setup['ticker']} — {setup['direction']} Setup
        </h2>

        <table style="border-collapse: collapse; width: 100%;">
            <tr style="background-color: #f2f2f2;">
                <td style="padding: 8px; border: 1px solid #ddd;"><b>Entry</b></td>
                <td style="padding: 8px; border: 1px solid #ddd;">${setup['entry']}</td>
            </tr>
            <tr>
                <td style="padding: 8px; border: 1px solid #ddd;"><b>Stop</b></td>
                <td style="padding: 8px; border: 1px solid #ddd;">${setup['stop']}</td>
            </tr>
            <tr style="background-color: #f2f2f2;">
                <td style="padding: 8px; border: 1px solid #ddd;"><b>Target 1 (2R)</b></td>
                <td style="padding: 8px; border: 1px solid #ddd;">${setup['target1']}</td>
            </tr>
            <tr>
                <td style="padding: 8px; border: 1px solid #ddd;"><b>Target 2 (3R)</b></td>
                <td style="padding: 8px; border: 1px solid #ddd;">${setup['target2']}</td>
            </tr>
            <tr style="background-color: #f2f2f2;">
                <td style="padding: 8px; border: 1px solid #ddd;"><b>Risk</b></td>
                <td style="padding: 8px; border: 1px solid #ddd;">${setup['risk_dollars']}</td>
            </tr>
            <tr>
                <td style="padding: 8px; border: 1px solid #ddd;"><b>Position Size</b></td>
                <td style="padding: 8px; border: 1px solid #ddd;">{setup['position_size']} shares</td>
            </tr>
            <tr style="background-color: #f2f2f2;">
                <td style="padding: 8px; border: 1px solid #ddd;"><b>R:R</b></td>
                <td style="padding: 8px; border: 1px solid #ddd;">{setup['rr']}:1</td>
            </tr>
            <tr>
                <td style="padding: 8px; border: 1px solid #ddd;"><b>ATR</b></td>
                <td style="padding: 8px; border: 1px solid #ddd;">{setup['atr']}</td>
            </tr>
            <tr style="background-color: #f2f2f2;">
                <td style="padding: 8px; border: 1px solid #ddd;"><b>Trigger</b></td>
                <td style="padding: 8px; border: 1px solid #ddd;">{setup['trigger_type']}</td>
            </tr>
            <tr>
                <td style="padding: 8px; border: 1px solid #ddd;"><b>Daily Bias</b></td>
                <td style="padding: 8px; border: 1px solid #ddd;">{setup['daily_bias']}</td>
            </tr>
            <tr style="background-color: #f2f2f2;">
                <td style="padding: 8px; border: 1px solid #ddd;"><b>1H Structure</b></td>
                <td style="padding: 8px; border: 1px solid #ddd;">{setup['h1_structure']}</td>
            </tr>
            <tr>
                <td style="padding: 8px; border: 1px solid #ddd;"><b>Confidence</b></td>
                <td style="padding: 8px; border: 1px solid #ddd;"><b>{setup['confidence']}</b></td>
            </tr>
            <tr style="background-color: #f2f2f2;">
                <td style="padding: 8px; border: 1px solid #ddd;"><b>Time</b></td>
                <td style="padding: 8px; border: 1px solid #ddd;">{setup['timestamp']}</td>
            </tr>
        </table>

        <br>
        <p style="color: gray; font-size: 12px;">
            This is an automated alert from your Trading Scanner. 
            Always verify setups before placing trades.
        </p>

        </body>
        </html>
        """

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = SENDER
        msg["To"] = RECEIVER
        msg.attach(MIMEText(body, "html"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SENDER, PASSWORD)
            server.sendmail(SENDER, RECEIVER, msg.as_string())

        print(f"  ✅ Email alert sent for {setup['ticker']}")

    except Exception as e:
        print(f"  ❌ Email alert failed: {e}")