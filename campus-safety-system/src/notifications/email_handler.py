"""
Email notification handler for sending alerts and reports
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from email.mime.application import MIMEApplication
from typing import List, Dict, Any, Optional
from datetime import datetime
import os
from pathlib import Path

logger = logging.getLogger(__name__)


class EmailHandler:
    """
    Handles email notifications for the Campus Safety System
    """
    
    def __init__(self, smtp_server: str, smtp_port: int, 
                 username: str, password: str, use_tls: bool = True):
        """
        Initialize email handler
        
        Args:
            smtp_server: SMTP server address
            smtp_port: SMTP server port
            username: Email username
            password: Email password
            use_tls: Whether to use TLS encryption
        """
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.use_tls = use_tls
        
        self.is_configured = all([smtp_server, username, password])
        
        if self.is_configured:
            logger.info("Email handler configured")
        else:
            logger.warning("Email handler not properly configured")
    
    def send_alert(self, to_emails: List[str], subject: str, 
                  message: str, priority: str = "medium",
                  attachments: List[str] = None) -> bool:
        """
        Send alert email
        
        Args:
            to_emails: List of recipient email addresses
            subject: Email subject
            message: Email message body
            priority: Alert priority (low, medium, high, critical)
            attachments: List of file paths to attach
            
        Returns:
            Success status
        """
        if not self.is_configured:
            logger.error("Email handler not configured")
            return False
        
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.username
            msg['To'] = ', '.join(to_emails)
            msg['Subject'] = f"[{priority.upper()}] Campus Safety Alert: {subject}"
            
            # Add timestamp
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Create HTML body
            html_body = f"""
            <html>
            <head></head>
            <body>
                <h2 style="color: {'red' if priority == 'critical' else 'orange' if priority == 'high' else 'blue'};">
                    Campus Safety Alert
                </h2>
                <p><strong>Priority:</strong> {priority.upper()}</p>
                <p><strong>Time:</strong> {timestamp}</p>
                <hr>
                <p>{message}</p>
                <hr>
                <p><em>This is an automated message from the Campus Safety System.</em></p>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html_body, 'html'))
            
            # Add attachments
            if attachments:
                for attachment_path in attachments:
                    if os.path.exists(attachment_path):
                        self._add_attachment(msg, attachment_path)
            
            # Send email
            return self._send_email(msg, to_emails)
            
        except Exception as e:
            logger.error(f"Error sending alert email: {e}")
            return False
    
    def send_incident_report(self, to_emails: List[str], 
                           incident_data: Dict[str, Any],
                           evidence_files: List[str] = None) -> bool:
        """
        Send detailed incident report
        
        Args:
            to_emails: Recipient email addresses
            incident_data: Incident information
            evidence_files: List of evidence file paths
            
        Returns:
            Success status
        """
        if not self.is_configured:
            return False
        
        try:
            incident_id = incident_data.get('incident_id', 'Unknown')
            camera_id = incident_data.get('camera_id', 'Unknown')
            event_type = incident_data.get('event_type', 'Unknown')
            priority = incident_data.get('priority', 'medium')
            timestamp = incident_data.get('timestamp', datetime.now().isoformat())
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.username
            msg['To'] = ', '.join(to_emails)
            msg['Subject'] = f"Incident Report - {incident_id}"
            
            # Create detailed HTML report
            html_body = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; }}
                    .header {{ background-color: #f0f0f0; padding: 10px; margin-bottom: 20px; }}
                    .priority-{priority.lower()} {{ 
                        color: {'red' if priority == 'critical' else 'orange' if priority == 'high' else 'blue'};
                        font-weight: bold;
                    }}
                    .info-table {{ border-collapse: collapse; width: 100%; }}
                    .info-table th, .info-table td {{ 
                        border: 1px solid #ddd; padding: 8px; text-align: left; 
                    }}
                    .info-table th {{ background-color: #f2f2f2; }}
                </style>
            </head>
            <body>
                <div class="header">
                    <h2>Campus Safety Incident Report</h2>
                    <p class="priority-{priority.lower()}">Priority: {priority.upper()}</p>
                </div>
                
                <table class="info-table">
                    <tr><th>Incident ID</th><td>{incident_id}</td></tr>
                    <tr><th>Camera ID</th><td>{camera_id}</td></tr>
                    <tr><th>Event Type</th><td>{event_type}</td></tr>
                    <tr><th>Timestamp</th><td>{timestamp}</td></tr>
                    <tr><th>Description</th><td>{incident_data.get('description', 'N/A')}</td></tr>
                </table>
                
                <h3>Detection Details</h3>
                <pre>{self._format_detection_data(incident_data.get('detection_data', {}))}</pre>
                
                <hr>
                <p><em>Generated by Campus Safety System on {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</em></p>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html_body, 'html'))
            
            # Add evidence files
            if evidence_files:
                for file_path in evidence_files:
                    if os.path.exists(file_path):
                        self._add_attachment(msg, file_path)
            
            return self._send_email(msg, to_emails)
            
        except Exception as e:
            logger.error(f"Error sending incident report: {e}")
            return False
    
    def send_daily_summary(self, to_emails: List[str],
                          summary_data: Dict[str, Any]) -> bool:
        """
        Send daily summary report
        
        Args:
            to_emails: Recipient email addresses
            summary_data: Summary statistics
            
        Returns:
            Success status
        """
        if not self.is_configured:
            return False
        
        try:
            date = datetime.now().strftime("%Y-%m-%d")
            
            msg = MIMEMultipart()
            msg['From'] = self.username
            msg['To'] = ', '.join(to_emails)
            msg['Subject'] = f"Campus Safety Daily Summary - {date}"
            
            # Create summary report
            total_incidents = summary_data.get('total_incidents', 0)
            by_priority = summary_data.get('by_priority', {})
            by_type = summary_data.get('by_type', {})
            resolution_rate = summary_data.get('resolution_rate', 0)
            
            html_body = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; }}
                    .summary-box {{ 
                        background-color: #f9f9f9; 
                        border: 1px solid #ddd; 
                        padding: 15px; 
                        margin: 10px 0; 
                    }}
                    .metric {{ font-size: 18px; font-weight: bold; }}
                    .chart-table {{ border-collapse: collapse; width: 100%; margin: 10px 0; }}
                    .chart-table th, .chart-table td {{ 
                        border: 1px solid #ddd; 
                        padding: 8px; 
                        text-align: left; 
                    }}
                </style>
            </head>
            <body>
                <h2>Campus Safety Daily Summary</h2>
                <p><strong>Date:</strong> {date}</p>
                
                <div class="summary-box">
                    <div class="metric">Total Incidents: {total_incidents}</div>
                </div>
                
                <div class="summary-box">
                    <div class="metric">Resolution Rate: {resolution_rate:.1f}%</div>
                </div>
                
                <h3>Incidents by Priority</h3>
                <table class="chart-table">
                    <tr><th>Priority</th><th>Count</th></tr>
            """
            
            for priority, count in by_priority.items():
                html_body += f"<tr><td>{priority}</td><td>{count}</td></tr>"
            
            html_body += """
                </table>
                
                <h3>Incidents by Type</h3>
                <table class="chart-table">
                    <tr><th>Event Type</th><th>Count</th></tr>
            """
            
            for event_type, count in by_type.items():
                html_body += f"<tr><td>{event_type}</td><td>{count}</td></tr>"
            
            html_body += """
                </table>
                
                <hr>
                <p><em>Generated by Campus Safety System</em></p>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html_body, 'html'))
            
            return self._send_email(msg, to_emails)
            
        except Exception as e:
            logger.error(f"Error sending daily summary: {e}")
            return False
    
    def _add_attachment(self, msg: MIMEMultipart, file_path: str):
        """Add file attachment to email message"""
        try:
            file_path = Path(file_path)
            
            with open(file_path, 'rb') as f:
                file_data = f.read()
            
            # Determine attachment type based on extension
            if file_path.suffix.lower() in ['.jpg', '.jpeg', '.png', '.gif']:
                attachment = MIMEImage(file_data)
            else:
                attachment = MIMEApplication(file_data)
            
            attachment.add_header('Content-Disposition', 'attachment', 
                                filename=file_path.name)
            msg.attach(attachment)
            
        except Exception as e:
            logger.error(f"Error adding attachment {file_path}: {e}")
    
    def _send_email(self, msg: MIMEMultipart, to_emails: List[str]) -> bool:
        """Send email message via SMTP"""
        try:
            # Create SMTP session
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            
            if self.use_tls:
                server.starttls()
            
            server.login(self.username, self.password)
            
            # Send email
            text = msg.as_string()
            server.sendmail(self.username, to_emails, text)
            server.quit()
            
            logger.info(f"Email sent successfully to {len(to_emails)} recipients")
            return True
            
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return False
    
    def _format_detection_data(self, detection_data: Dict[str, Any]) -> str:
        """Format detection data for email display"""
        try:
            import json
            return json.dumps(detection_data, indent=2)
        except:
            return str(detection_data)
    
    def test_connection(self) -> bool:
        """Test SMTP connection"""
        if not self.is_configured:
            return False
        
        try:
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            if self.use_tls:
                server.starttls()
            server.login(self.username, self.password)
            server.quit()
            
            logger.info("SMTP connection test successful")
            return True
            
        except Exception as e:
            logger.error(f"SMTP connection test failed: {e}")
            return False
    
    def get_configuration(self) -> Dict[str, Any]:
        """Get email configuration (without sensitive data)"""
        return {
            'smtp_server': self.smtp_server,
            'smtp_port': self.smtp_port,
            'username': self.username,
            'use_tls': self.use_tls,
            'is_configured': self.is_configured
        }