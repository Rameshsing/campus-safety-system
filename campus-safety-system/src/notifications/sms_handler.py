"""
SMS notification handler for sending urgent alerts
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

try:
    from twilio.rest import Client
    TWILIO_AVAILABLE = True
except ImportError:
    TWILIO_AVAILABLE = False
    logger.warning("Twilio not available. Install with: pip install twilio")


class SMSHandler:
    """
    Handles SMS notifications using Twilio service
    """
    
    def __init__(self, account_sid: str = None, auth_token: str = None, 
                 from_number: str = None):
        """
        Initialize SMS handler
        
        Args:
            account_sid: Twilio Account SID
            auth_token: Twilio Auth Token
            from_number: Twilio phone number to send from
        """
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.from_number = from_number
        
        self.client = None
        self.is_configured = False
        
        if TWILIO_AVAILABLE and all([account_sid, auth_token, from_number]):
            try:
                self.client = Client(account_sid, auth_token)
                self.is_configured = True
                logger.info("SMS handler configured with Twilio")
            except Exception as e:
                logger.error(f"Error initializing Twilio client: {e}")
        else:
            logger.warning("SMS handler not configured (missing credentials or Twilio not available)")
    
    def send_alert(self, to_numbers: List[str], message: str, 
                  priority: str = "medium") -> Dict[str, Any]:
        """
        Send SMS alert to multiple numbers
        
        Args:
            to_numbers: List of phone numbers to send to
            message: SMS message content
            priority: Alert priority
            
        Returns:
            Dictionary with success status and details
        """
        if not self.is_configured:
            logger.error("SMS handler not configured")
            return {
                'success': False,
                'error': 'SMS handler not configured',
                'sent_count': 0,
                'failed_count': len(to_numbers)
            }
        
        results = {
            'success': True,
            'sent_count': 0,
            'failed_count': 0,
            'details': []
        }
        
        # Add priority prefix
        priority_prefix = {
            'critical': '🚨 CRITICAL',
            'high': '⚠️ HIGH',
            'medium': '📢 ALERT',
            'low': 'ℹ️ INFO'
        }.get(priority.lower(), '📢 ALERT')
        
        formatted_message = f"{priority_prefix}: {message}"
        
        # Truncate message if too long (SMS limit ~160 chars)
        if len(formatted_message) > 160:
            formatted_message = formatted_message[:157] + "..."
        
        for phone_number in to_numbers:
            try:
                # Send SMS
                message_instance = self.client.messages.create(
                    body=formatted_message,
                    from_=self.from_number,
                    to=phone_number
                )
                
                results['sent_count'] += 1
                results['details'].append({
                    'number': phone_number,
                    'success': True,
                    'message_sid': message_instance.sid
                })
                
                logger.info(f"SMS sent to {phone_number}: {message_instance.sid}")
                
            except Exception as e:
                results['failed_count'] += 1
                results['details'].append({
                    'number': phone_number,
                    'success': False,
                    'error': str(e)
                })
                
                logger.error(f"Failed to send SMS to {phone_number}: {e}")
        
        # Overall success if at least one message sent
        results['success'] = results['sent_count'] > 0
        
        return results
    
    def send_incident_alert(self, to_numbers: List[str], 
                           incident_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Send SMS alert for a specific incident
        
        Args:
            to_numbers: Phone numbers to notify
            incident_data: Incident information
            
        Returns:
            Send results
        """
        incident_id = incident_data.get('incident_id', 'Unknown')
        camera_id = incident_data.get('camera_id', 'Unknown')
        event_type = incident_data.get('event_type', 'Unknown')
        priority = incident_data.get('priority', 'medium')
        
        # Create concise message
        message = f"Incident {incident_id}: {event_type} detected on {camera_id}"
        
        return self.send_alert(to_numbers, message, priority)
    
    def send_system_status(self, to_numbers: List[str], 
                          status_message: str) -> Dict[str, Any]:
        """
        Send system status update
        
        Args:
            to_numbers: Phone numbers to notify
            status_message: Status message
            
        Returns:
            Send results
        """
        timestamp = datetime.now().strftime("%H:%M")
        message = f"[{timestamp}] System: {status_message}"
        
        return self.send_alert(to_numbers, message, priority="low")
    
    def test_connection(self, test_number: str) -> bool:
        """
        Test SMS sending capability
        
        Args:
            test_number: Phone number to send test message to
            
        Returns:
            Success status
        """
        if not self.is_configured:
            return False
        
        try:
            test_message = f"Test message from Campus Safety System at {datetime.now().strftime('%H:%M')}"
            
            result = self.send_alert([test_number], test_message, priority="low")
            
            return result['success']
            
        except Exception as e:
            logger.error(f"SMS test failed: {e}")
            return False
    
    def get_configuration(self) -> Dict[str, Any]:
        """Get SMS configuration (without sensitive data)"""
        return {
            'is_configured': self.is_configured,
            'from_number': self.from_number,
            'twilio_available': TWILIO_AVAILABLE,
            'account_sid': self.account_sid[:8] + "..." if self.account_sid else None
        }


# Alternative SMS handler for systems without Twilio
class BasicSMSHandler:
    """
    Basic SMS handler for systems that can't use Twilio
    This is a placeholder that logs messages instead of sending them
    """
    
    def __init__(self):
        self.is_configured = True
        logger.info("Basic SMS handler initialized (logging mode)")
    
    def send_alert(self, to_numbers: List[str], message: str, 
                  priority: str = "medium") -> Dict[str, Any]:
        """Log SMS instead of sending (for testing/development)"""
        logger.info(f"SMS Alert [{priority.upper()}] to {len(to_numbers)} numbers: {message}")
        
        return {
            'success': True,
            'sent_count': len(to_numbers),
            'failed_count': 0,
            'details': [{'number': num, 'success': True} for num in to_numbers]
        }
    
    def send_incident_alert(self, to_numbers: List[str], 
                           incident_data: Dict[str, Any]) -> Dict[str, Any]:
        """Log incident alert"""
        incident_id = incident_data.get('incident_id', 'Unknown')
        event_type = incident_data.get('event_type', 'Unknown')
        
        message = f"Incident {incident_id}: {event_type}"
        return self.send_alert(to_numbers, message)
    
    def test_connection(self, test_number: str) -> bool:
        """Test always succeeds for basic handler"""
        logger.info(f"SMS test to {test_number}: OK (logging mode)")
        return True