"""Notification and alert delivery tools."""

from typing import Type

from pydantic import BaseModel, Field

from crewai.tools import BaseTool


class NotificationInput(BaseModel):
    """Input schema for sending notifications."""

    recipient: str = Field(..., description="Email address or notification channel recipient")
    subject: str = Field(..., description="Subject line for the notification")
    message: str = Field(..., description="Main message content")
    priority: str = Field(default="normal", description="Priority level: low, normal, high, urgent")


class NotificationTool(BaseTool):
    """
    Placeholder tool for notification delivery.
    
    Future implementations can use:
    - Email (SMTP, SendGrid, AWS SES)
    - Slack/Teams
    - SMS (Twilio)
    - Webhooks
    """

    name: str = "notification_sender"
    description: str = (
        "Sends notifications (alerts, summaries, recommendations) to specified recipients. "
        "Supports email and other channels."
    )
    args_schema: Type[BaseModel] = NotificationInput

    def _run(self, recipient: str, subject: str, message: str, priority: str = "normal") -> str:
        """
        Placeholder implementation - logs notification without sending.
        
        To enable, integrate with a notification service:
        - Email: Configure SMTP or use SendGrid/SES
        - Slack: Add SLACK_BOT_TOKEN
        - SMS: Add TWILIO_API_KEY
        - Webhooks: Configure WEBHOOK_URL
        """
        return (
            f"Notification logged (not sent):\n"
            f"To: {recipient}\n"
            f"Subject: {subject}\n"
            f"Priority: {priority}\n"
            f"Message preview: {message[:100]}...\n\n"
            f"NOTE: This is a placeholder. To enable notifications:\n"
            f"1. Add credentials to .env (EMAIL_KEY, SLACK_TOKEN, etc.)\n"
            f"2. Choose a notification backend\n"
            f"3. Replace this implementation with actual delivery logic"
        )
