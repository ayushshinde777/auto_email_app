from flask import Flask, render_template, request, redirect, flash
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from smtplib import SMTP
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = "secret123"

# 🔹 Store credentials in environment variables on Render
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "your@gmail.com")
APP_PASSWORD = os.getenv("APP_PASSWORD", "your-app-password")

# Background scheduler
scheduler = BackgroundScheduler()
scheduler.start()

def send_email_job(recipient, subject, body, attachments):
    try:
        msg = MIMEMultipart()
        msg["From"] = SENDER_EMAIL
        msg["To"] = recipient
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        # Attach files
        for filename, data in attachments:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(data)
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", f"attachment; filename={filename}")
            msg.attach(part)

        with SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(SENDER_EMAIL, APP_PASSWORD)
            server.sendmail(SENDER_EMAIL, recipient, msg.as_string())

        print(f"✅ Email sent to {recipient}")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        recipient = request.form["recipient"]
        subject = request.form["subject"]
        body = request.form["body"]
        send_time_str = request.form.get("send_time")

        # Collect attachments
        files = request.files.getlist("attachments")
        attachments = [(f.filename, f.read()) for f in files if f and f.filename]

        # 🔹 Schedule or send immediately
        if send_time_str:
            send_time = datetime.strptime(send_time_str, "%Y-%m-%dT%H:%M")
            scheduler.add_job(
                send_email_job,
                "date",
                run_date=send_time,
                args=[recipient, subject, body, attachments]
            )
            flash(f"⏳ Email scheduled for {send_time}", "info")
        else:
            send_email_job(recipient, subject, body, attachments)
            flash("✅ Email sent immediately!", "success")

        return redirect("/")

    return render_template("home.html")

if __name__ == "__main__":
    app.run(debug=True)
