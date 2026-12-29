# Email_Agent
## email_agent (Python 3.9+, no extra packages)
    cd email_agent
    python test_agent.py
    python agent.py                 # dry run, prints the digest
    export SMTP_USER=you@gmail.com SMTP_PASSWORD=app-password MAIL_TO=you@gmail.com
    python agent.py --send --every 24
