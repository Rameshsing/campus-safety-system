"""
Rule engine for evaluating detection results and triggering events
"""

import logging
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, time as dt_time
import json
from enum import Enum

logger = logging.getLogger(__name__)


class Priority(Enum):
    """Event priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RuleCondition:
    """Represents a single rule condition"""
    
    def __init__(self, field: str, operator: str, value: Any, description: str = ""):
        self.field = field
        self.operator = operator
        self.value = value
        self.description = description
    
    def evaluate(self, data: Dict[str, Any]) -> bool:
        """Evaluate condition against data"""
        try:
            # Get field value from nested dict using dot notation
            field_value = self._get_nested_value(data, self.field)
            
            if field_value is None:
                return False
            
            # Evaluate based on operator
            if self.operator == "eq":
                return field_value == self.value
            elif self.operator == "ne":
                return field_value != self.value
            elif self.operator == "gt":
                return field_value > self.value
            elif self.operator == "gte":
                return field_value >= self.value
            elif self.operator == "lt":
                return field_value < self.value
            elif self.operator == "lte":
                return field_value <= self.value
            elif self.operator == "in":
                return field_value in self.value
            elif self.operator == "not_in":
                return field_value not in self.value
            elif self.operator == "contains":
                return self.value in str(field_value)
            elif self.operator == "exists":
                return field_value is not None
            else:
                logger.warning(f"Unknown operator: {self.operator}")
                return False
        
        except Exception as e:
            logger.error(f"Error evaluating condition {self.field} {self.operator} {self.value}: {e}")
            return False
    
    def _get_nested_value(self, data: Dict, field_path: str) -> Any:
        """Get value from nested dictionary using dot notation"""
        keys = field_path.split('.')
        value = data
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return None
        
        return value
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'field': self.field,
            'operator': self.operator,
            'value': self.value,
            'description': self.description
        }


class Rule:
    """Represents a detection rule with conditions and actions"""
    
    def __init__(self, rule_id: str, name: str, description: str = ""):
        self.rule_id = rule_id
        self.name = name
        self.description = description
        self.conditions: List[RuleCondition] = []
        self.actions: List[Dict[str, Any]] = []
        self.enabled = True
        self.priority = Priority.MEDIUM
        
        # Timing constraints
        self.time_constraints: Optional[Dict[str, Any]] = None
        
        # Zone constraints
        self.zone_constraints: Optional[List[str]] = None
        
        # Cooldown period (seconds)
        self.cooldown_period = 60
        self.last_triggered = None
        
        # Statistics
        self.trigger_count = 0
        self.last_evaluation_result = False
    
    def add_condition(self, field: str, operator: str, value: Any, description: str = ""):
        """Add a condition to the rule"""
        condition = RuleCondition(field, operator, value, description)
        self.conditions.append(condition)
    
    def add_action(self, action_type: str, parameters: Dict[str, Any]):
        """Add an action to be triggered when rule matches"""
        action = {
            'type': action_type,
            'parameters': parameters
        }
        self.actions.append(action)
    
    def set_time_constraint(self, start_time: str, end_time: str):
        """Set time constraints for rule (24-hour format: HH:MM)"""
        self.time_constraints = {
            'start': start_time,
            'end': end_time
        }
    
    def set_zone_constraint(self, zones: List[str]):
        """Set zone constraints for rule"""
        self.zone_constraints = zones
    
    def evaluate(self, data: Dict[str, Any]) -> bool:
        """
        Evaluate rule against data
        
        Args:
            data: Detection and context data
            
        Returns:
            True if rule conditions are met
        """
        if not self.enabled:
            return False
        
        try:
            # Check time constraints
            if self.time_constraints and not self._check_time_constraint():
                return False
            
            # Check zone constraints
            if self.zone_constraints and not self._check_zone_constraint(data):
                return False
            
            # Check cooldown period
            if not self._check_cooldown():
                return False
            
            # Evaluate all conditions (AND logic)
            result = True
            for condition in self.conditions:
                if not condition.evaluate(data):
                    result = False
                    break
            
            self.last_evaluation_result = result
            
            if result:
                self.trigger_count += 1
                self.last_triggered = datetime.now()
                logger.info(f"Rule '{self.name}' triggered")
            
            return result
            
        except Exception as e:
            logger.error(f"Error evaluating rule '{self.name}': {e}")
            return False
    
    def _check_time_constraint(self) -> bool:
        """Check if current time is within rule's time constraints"""
        if not self.time_constraints:
            return True
        
        try:
            current_time = datetime.now().time()
            start_time = dt_time.fromisoformat(self.time_constraints['start'])
            end_time = dt_time.fromisoformat(self.time_constraints['end'])
            
            # Handle overnight time ranges
            if start_time <= end_time:
                return start_time <= current_time <= end_time
            else:
                return current_time >= start_time or current_time <= end_time
        
        except Exception as e:
            logger.error(f"Error checking time constraint: {e}")
            return True
    
    def _check_zone_constraint(self, data: Dict[str, Any]) -> bool:
        """Check if detection is in allowed zones"""
        if not self.zone_constraints:
            return True
        
        # Check if any detection zones match constraint zones
        detection_zones = data.get('zones', [])
        if not detection_zones:
            return True
        
        return any(zone in self.zone_constraints for zone in detection_zones)
    
    def _check_cooldown(self) -> bool:
        """Check if enough time has passed since last trigger"""
        if not self.last_triggered:
            return True
        
        time_since_last = (datetime.now() - self.last_triggered).total_seconds()
        return time_since_last >= self.cooldown_period
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert rule to dictionary"""
        return {
            'rule_id': self.rule_id,
            'name': self.name,
            'description': self.description,
            'conditions': [c.to_dict() for c in self.conditions],
            'actions': self.actions,
            'enabled': self.enabled,
            'priority': self.priority.value,
            'time_constraints': self.time_constraints,
            'zone_constraints': self.zone_constraints,
            'cooldown_period': self.cooldown_period,
            'trigger_count': self.trigger_count,
            'last_triggered': self.last_triggered.isoformat() if self.last_triggered else None
        }


class RuleEngine:
    """
    Main rule engine for evaluating detection results and triggering events
    """
    
    def __init__(self):
        self.rules: Dict[str, Rule] = {}
        self.event_handlers: Dict[str, Callable] = {}
        
        # Statistics
        self.total_evaluations = 0
        self.total_triggers = 0
        
        logger.info("Rule engine initialized")
    
    def add_rule(self, rule: Rule):
        """Add a rule to the engine"""
        self.rules[rule.rule_id] = rule
        logger.info(f"Added rule: {rule.name} ({rule.rule_id})")
    
    def remove_rule(self, rule_id: str):
        """Remove a rule from the engine"""
        if rule_id in self.rules:
            rule_name = self.rules[rule_id].name
            del self.rules[rule_id]
            logger.info(f"Removed rule: {rule_name} ({rule_id})")
        else:
            logger.warning(f"Rule not found: {rule_id}")
    
    def enable_rule(self, rule_id: str):
        """Enable a rule"""
        if rule_id in self.rules:
            self.rules[rule_id].enabled = True
            logger.info(f"Enabled rule: {rule_id}")
    
    def disable_rule(self, rule_id: str):
        """Disable a rule"""
        if rule_id in self.rules:
            self.rules[rule_id].enabled = False
            logger.info(f"Disabled rule: {rule_id}")
    
    def register_event_handler(self, action_type: str, handler: Callable):
        """Register an event handler for specific action types"""
        self.event_handlers[action_type] = handler
        logger.info(f"Registered event handler for: {action_type}")
    
    def evaluate_all_rules(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Evaluate all rules against detection data
        
        Args:
            data: Detection and context data
            
        Returns:
            List of triggered events
        """
        self.total_evaluations += 1
        triggered_events = []
        
        for rule in self.rules.values():
            if rule.evaluate(data):
                # Create event for triggered rule
                event = self._create_event(rule, data)
                triggered_events.append(event)
                
                # Execute rule actions
                self._execute_rule_actions(rule, event, data)
                
                self.total_triggers += 1
        
        return triggered_events
    
    def _create_event(self, rule: Rule, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create an event from a triggered rule"""
        event = {
            'event_id': f"{rule.rule_id}_{int(datetime.now().timestamp())}",
            'rule_id': rule.rule_id,
            'rule_name': rule.name,
            'priority': rule.priority.value,
            'timestamp': datetime.now().isoformat(),
            'camera_id': data.get('camera_id', 'unknown'),
            'detection_data': data,
            'actions': rule.actions.copy()
        }
        
        return event
    
    def _execute_rule_actions(self, rule: Rule, event: Dict[str, Any], data: Dict[str, Any]):
        """Execute actions for a triggered rule"""
        for action in rule.actions:
            action_type = action['type']
            parameters = action['parameters']
            
            if action_type in self.event_handlers:
                try:
                    handler = self.event_handlers[action_type]
                    handler(event, parameters, data)
                except Exception as e:
                    logger.error(f"Error executing action {action_type}: {e}")
            else:
                logger.warning(f"No handler registered for action type: {action_type}")
    
    def create_default_rules(self):
        """Create a set of default rules for common scenarios"""
        
        # Rule 1: Person detected after hours
        after_hours_rule = Rule("after_hours_detection", "After Hours Person Detection")
        after_hours_rule.description = "Detect persons during non-business hours"
        after_hours_rule.add_condition("detections.persons", "gt", 0, "At least one person detected")
        after_hours_rule.set_time_constraint("18:00", "08:00")  # 6 PM to 8 AM
        after_hours_rule.add_action("send_alert", {"message": "Person detected after hours", "urgency": "medium"})
        after_hours_rule.add_action("save_clip", {"duration": 30})
        after_hours_rule.priority = Priority.HIGH
        self.add_rule(after_hours_rule)
        
        # Rule 2: Violence detection
        violence_rule = Rule("violence_detection", "Violence Detection")
        violence_rule.description = "Detect violent behavior"
        violence_rule.add_condition("detections.violence.detected", "eq", True, "Violence detected")
        violence_rule.add_condition("detections.violence.confidence", "gte", 0.7, "High confidence violence")
        violence_rule.add_action("send_alert", {"message": "Violence detected!", "urgency": "critical"})
        violence_rule.add_action("save_clip", {"duration": 60})
        violence_rule.priority = Priority.CRITICAL
        violence_rule.cooldown_period = 30  # 30 second cooldown
        self.add_rule(violence_rule)
        
        # Rule 3: Crowd detection
        crowd_rule = Rule("crowd_detection", "Crowd Formation")
        crowd_rule.description = "Detect unusual crowd formation"
        crowd_rule.add_condition("detections.persons", "gte", 10, "Large number of people")
        crowd_rule.add_action("send_alert", {"message": "Large crowd detected", "urgency": "medium"})
        crowd_rule.priority = Priority.MEDIUM
        crowd_rule.cooldown_period = 120  # 2 minute cooldown
        self.add_rule(crowd_rule)
        
        # Rule 4: Loitering detection
        loitering_rule = Rule("loitering_detection", "Loitering Detection")
        loitering_rule.description = "Detect people loitering in restricted areas"
        loitering_rule.add_condition("tracking.loitering_tracks", "gt", 0, "Loitering detected")
        loitering_rule.add_action("send_alert", {"message": "Loitering detected", "urgency": "low"})
        loitering_rule.priority = Priority.LOW
        loitering_rule.cooldown_period = 300  # 5 minute cooldown
        self.add_rule(loitering_rule)
        
        # Rule 5: Unauthorized face detection
        unauthorized_face_rule = Rule("unauthorized_face", "Unauthorized Person")
        unauthorized_face_rule.description = "Detect unknown faces in restricted areas"
        unauthorized_face_rule.add_condition("detections.faces", "gt", 0, "Face detected")
        unauthorized_face_rule.add_condition("detections.unknown_faces", "gt", 0, "Unknown face detected")
        unauthorized_face_rule.set_zone_constraint(["restricted_zone", "lab_area"])
        unauthorized_face_rule.add_action("send_alert", {"message": "Unauthorized person detected", "urgency": "high"})
        unauthorized_face_rule.add_action("save_clip", {"duration": 45})
        unauthorized_face_rule.priority = Priority.HIGH
        self.add_rule(unauthorized_face_rule)
        
        logger.info("Created 5 default rules")
    
    def load_rules_from_json(self, json_path: str):
        """Load rules from JSON file"""
        try:
            with open(json_path, 'r') as f:
                rules_data = json.load(f)
            
            for rule_data in rules_data:
                rule = Rule(rule_data['rule_id'], rule_data['name'], rule_data.get('description', ''))
                
                # Load conditions
                for cond_data in rule_data.get('conditions', []):
                    rule.add_condition(
                        cond_data['field'],
                        cond_data['operator'],
                        cond_data['value'],
                        cond_data.get('description', '')
                    )
                
                # Load actions
                for action_data in rule_data.get('actions', []):
                    rule.add_action(action_data['type'], action_data['parameters'])
                
                # Load other properties
                rule.enabled = rule_data.get('enabled', True)
                rule.priority = Priority(rule_data.get('priority', 'medium'))
                rule.cooldown_period = rule_data.get('cooldown_period', 60)
                
                if 'time_constraints' in rule_data and rule_data['time_constraints']:
                    tc = rule_data['time_constraints']
                    rule.set_time_constraint(tc['start'], tc['end'])
                
                if 'zone_constraints' in rule_data and rule_data['zone_constraints']:
                    rule.set_zone_constraint(rule_data['zone_constraints'])
                
                self.add_rule(rule)
            
            logger.info(f"Loaded {len(rules_data)} rules from {json_path}")
            
        except Exception as e:
            logger.error(f"Error loading rules from {json_path}: {e}")
    
    def save_rules_to_json(self, json_path: str):
        """Save rules to JSON file"""
        try:
            rules_data = [rule.to_dict() for rule in self.rules.values()]
            
            with open(json_path, 'w') as f:
                json.dump(rules_data, f, indent=2)
            
            logger.info(f"Saved {len(rules_data)} rules to {json_path}")
            
        except Exception as e:
            logger.error(f"Error saving rules to {json_path}: {e}")
    
    def get_rule_statistics(self) -> Dict[str, Any]:
        """Get rule engine statistics"""
        enabled_rules = sum(1 for rule in self.rules.values() if rule.enabled)
        
        return {
            'total_rules': len(self.rules),
            'enabled_rules': enabled_rules,
            'disabled_rules': len(self.rules) - enabled_rules,
            'total_evaluations': self.total_evaluations,
            'total_triggers': self.total_triggers,
            'trigger_rate': self.total_triggers / max(self.total_evaluations, 1)
        }
    
    def get_rule_details(self, rule_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific rule"""
        if rule_id in self.rules:
            return self.rules[rule_id].to_dict()
        return None
    
    def list_rules(self) -> List[Dict[str, Any]]:
        """List all rules with basic information"""
        return [
            {
                'rule_id': rule.rule_id,
                'name': rule.name,
                'enabled': rule.enabled,
                'priority': rule.priority.value,
                'trigger_count': rule.trigger_count
            }
            for rule in self.rules.values()
        ]