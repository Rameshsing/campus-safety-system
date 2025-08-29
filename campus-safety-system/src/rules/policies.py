"""
Policy management for Campus Safety System
Provides higher-level policy abstractions on top of the rule engine
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from enum import Enum
import json

from .rule_engine import Rule, RuleEngine, Priority

logger = logging.getLogger(__name__)


class PolicyLevel(Enum):
    """Security policy levels"""
    MINIMAL = "minimal"
    STANDARD = "standard"
    STRICT = "strict"
    MAXIMUM = "maximum"


class PolicyTemplate:
    """Template for creating common policy configurations"""
    
    def __init__(self, name: str, description: str, level: PolicyLevel):
        self.name = name
        self.description = description
        self.level = level
        self.rules: List[Dict[str, Any]] = []
        self.settings: Dict[str, Any] = {}
    
    def add_rule_template(self, rule_data: Dict[str, Any]):
        """Add a rule template to this policy"""
        self.rules.append(rule_data)
    
    def set_settings(self, settings: Dict[str, Any]):
        """Set policy-level settings"""
        self.settings = settings
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'name': self.name,
            'description': self.description,
            'level': self.level.value,
            'rules': self.rules,
            'settings': self.settings
        }


class PolicyManager:
    """
    Manages security policies and applies them to the rule engine
    """
    
    def __init__(self, rule_engine: RuleEngine):
        self.rule_engine = rule_engine
        self.active_policy: Optional[str] = None
        self.policy_templates: Dict[str, PolicyTemplate] = {}
        
        # Create default policy templates
        self._create_default_policy_templates()
        
        logger.info("Policy manager initialized")
    
    def _create_default_policy_templates(self):
        """Create default policy templates for different security levels"""
        
        # Minimal Security Policy
        minimal_policy = PolicyTemplate(
            "minimal_security",
            "Basic security monitoring with minimal alerts",
            PolicyLevel.MINIMAL
        )
        
        minimal_policy.add_rule_template({
            'rule_id': 'minimal_violence',
            'name': 'Violence Detection (High Confidence)',
            'description': 'Detect only high-confidence violence',
            'conditions': [
                {'field': 'detections.violence.detected', 'operator': 'eq', 'value': True},
                {'field': 'detections.violence.confidence', 'operator': 'gte', 'value': 0.9}
            ],
            'actions': [
                {'type': 'send_alert', 'parameters': {'message': 'Violence detected', 'urgency': 'high'}}
            ],
            'priority': 'high',
            'cooldown_period': 60
        })
        
        minimal_policy.set_settings({
            'person_detection_threshold': 0.7,
            'face_recognition_threshold': 0.8,
            'violence_detection_threshold': 0.9,
            'crowd_threshold': 20
        })
        
        self.policy_templates['minimal_security'] = minimal_policy
        
        # Standard Security Policy
        standard_policy = PolicyTemplate(
            "standard_security",
            "Standard security monitoring with balanced sensitivity",
            PolicyLevel.STANDARD
        )
        
        standard_policy.add_rule_template({
            'rule_id': 'standard_after_hours',
            'name': 'After Hours Detection',
            'description': 'Detect people during non-business hours',
            'conditions': [
                {'field': 'detections.persons', 'operator': 'gt', 'value': 0}
            ],
            'actions': [
                {'type': 'send_alert', 'parameters': {'message': 'After hours activity', 'urgency': 'medium'}},
                {'type': 'save_clip', 'parameters': {'duration': 30}}
            ],
            'time_constraints': {'start': '18:00', 'end': '08:00'},
            'priority': 'medium',
            'cooldown_period': 120
        })
        
        standard_policy.add_rule_template({
            'rule_id': 'standard_violence',
            'name': 'Violence Detection',
            'description': 'Detect violent behavior',
            'conditions': [
                {'field': 'detections.violence.detected', 'operator': 'eq', 'value': True},
                {'field': 'detections.violence.confidence', 'operator': 'gte', 'value': 0.7}
            ],
            'actions': [
                {'type': 'send_alert', 'parameters': {'message': 'Violence detected!', 'urgency': 'critical'}},
                {'type': 'save_clip', 'parameters': {'duration': 60}}
            ],
            'priority': 'critical',
            'cooldown_period': 30
        })
        
        standard_policy.add_rule_template({
            'rule_id': 'standard_crowd',
            'name': 'Crowd Formation',
            'description': 'Detect large crowds',
            'conditions': [
                {'field': 'detections.persons', 'operator': 'gte', 'value': 10}
            ],
            'actions': [
                {'type': 'send_alert', 'parameters': {'message': 'Large crowd detected', 'urgency': 'medium'}}
            ],
            'priority': 'medium',
            'cooldown_period': 300
        })
        
        standard_policy.set_settings({
            'person_detection_threshold': 0.6,
            'face_recognition_threshold': 0.7,
            'violence_detection_threshold': 0.7,
            'crowd_threshold': 10
        })
        
        self.policy_templates['standard_security'] = standard_policy
        
        # Strict Security Policy
        strict_policy = PolicyTemplate(
            "strict_security",
            "Strict security monitoring with high sensitivity",
            PolicyLevel.STRICT
        )
        
        strict_policy.add_rule_template({
            'rule_id': 'strict_person_detection',
            'name': 'Person Detection (Any Time)',
            'description': 'Detect any person during restricted hours',
            'conditions': [
                {'field': 'detections.persons', 'operator': 'gt', 'value': 0}
            ],
            'actions': [
                {'type': 'send_alert', 'parameters': {'message': 'Person detected', 'urgency': 'medium'}},
                {'type': 'save_clip', 'parameters': {'duration': 30}}
            ],
            'time_constraints': {'start': '20:00', 'end': '06:00'},
            'priority': 'medium',
            'cooldown_period': 60
        })
        
        strict_policy.add_rule_template({
            'rule_id': 'strict_unauthorized_face',
            'name': 'Unauthorized Face Detection',
            'description': 'Detect unknown faces in any area',
            'conditions': [
                {'field': 'detections.faces', 'operator': 'gt', 'value': 0},
                {'field': 'detections.unknown_faces', 'operator': 'gt', 'value': 0}
            ],
            'actions': [
                {'type': 'send_alert', 'parameters': {'message': 'Unauthorized person', 'urgency': 'high'}},
                {'type': 'save_clip', 'parameters': {'duration': 45}}
            ],
            'priority': 'high',
            'cooldown_period': 30
        })
        
        strict_policy.add_rule_template({
            'rule_id': 'strict_loitering',
            'name': 'Loitering Detection',
            'description': 'Detect loitering behavior',
            'conditions': [
                {'field': 'tracking.loitering_tracks', 'operator': 'gt', 'value': 0}
            ],
            'actions': [
                {'type': 'send_alert', 'parameters': {'message': 'Loitering detected', 'urgency': 'medium'}}
            ],
            'priority': 'medium',
            'cooldown_period': 180
        })
        
        strict_policy.set_settings({
            'person_detection_threshold': 0.5,
            'face_recognition_threshold': 0.6,
            'violence_detection_threshold': 0.6,
            'crowd_threshold': 5
        })
        
        self.policy_templates['strict_security'] = strict_policy
        
        # Maximum Security Policy
        maximum_policy = PolicyTemplate(
            "maximum_security",
            "Maximum security with highest sensitivity and comprehensive monitoring",
            PolicyLevel.MAXIMUM
        )
        
        maximum_policy.add_rule_template({
            'rule_id': 'max_any_movement',
            'name': 'Any Movement Detection',
            'description': 'Detect any movement in sensitive areas',
            'conditions': [
                {'field': 'detections.persons', 'operator': 'gt', 'value': 0}
            ],
            'actions': [
                {'type': 'send_alert', 'parameters': {'message': 'Movement detected', 'urgency': 'medium'}},
                {'type': 'save_clip', 'parameters': {'duration': 60}}
            ],
            'zone_constraints': ['restricted_zone', 'server_room'],
            'priority': 'high',
            'cooldown_period': 30
        })
        
        maximum_policy.add_rule_template({
            'rule_id': 'max_multiple_persons',
            'name': 'Multiple Person Alert',
            'description': 'Alert when multiple people are detected',
            'conditions': [
                {'field': 'detections.persons', 'operator': 'gte', 'value': 2}
            ],
            'actions': [
                {'type': 'send_alert', 'parameters': {'message': 'Multiple people detected', 'urgency': 'medium'}}
            ],
            'priority': 'medium',
            'cooldown_period': 60
        })
        
        maximum_policy.set_settings({
            'person_detection_threshold': 0.4,
            'face_recognition_threshold': 0.5,
            'violence_detection_threshold': 0.5,
            'crowd_threshold': 3
        })
        
        self.policy_templates['maximum_security'] = maximum_policy
        
        logger.info("Created 4 default policy templates")
    
    def apply_policy(self, policy_name: str, camera_zones: Optional[List[str]] = None) -> bool:
        """
        Apply a policy to the rule engine
        
        Args:
            policy_name: Name of the policy template to apply
            camera_zones: Optional list of zones to apply policy to
            
        Returns:
            Success status
        """
        if policy_name not in self.policy_templates:
            logger.error(f"Policy template not found: {policy_name}")
            return False
        
        try:
            policy = self.policy_templates[policy_name]
            
            # Clear existing rules if applying new policy
            if self.active_policy != policy_name:
                self._clear_policy_rules()
            
            # Create and add rules from policy template
            for rule_template in policy.rules:
                rule = Rule(
                    rule_template['rule_id'],
                    rule_template['name'],
                    rule_template.get('description', '')
                )
                
                # Add conditions
                for cond in rule_template.get('conditions', []):
                    rule.add_condition(
                        cond['field'],
                        cond['operator'],
                        cond['value'],
                        cond.get('description', '')
                    )
                
                # Add actions
                for action in rule_template.get('actions', []):
                    rule.add_action(action['type'], action['parameters'])
                
                # Set properties
                rule.enabled = rule_template.get('enabled', True)
                rule.priority = Priority(rule_template.get('priority', 'medium'))
                rule.cooldown_period = rule_template.get('cooldown_period', 60)
                
                # Set constraints
                if 'time_constraints' in rule_template:
                    tc = rule_template['time_constraints']
                    rule.set_time_constraint(tc['start'], tc['end'])
                
                zone_constraints = rule_template.get('zone_constraints', camera_zones)
                if zone_constraints:
                    rule.set_zone_constraint(zone_constraints)
                
                # Add rule to engine
                self.rule_engine.add_rule(rule)
            
            self.active_policy = policy_name
            logger.info(f"Applied policy: {policy_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error applying policy {policy_name}: {e}")
            return False
    
    def _clear_policy_rules(self):
        """Clear all policy-generated rules from rule engine"""
        if not self.active_policy:
            return
        
        policy = self.policy_templates.get(self.active_policy)
        if policy:
            for rule_template in policy.rules:
                self.rule_engine.remove_rule(rule_template['rule_id'])
    
    def create_custom_policy(self, policy_name: str, description: str, 
                            rules: List[Dict[str, Any]], settings: Dict[str, Any]) -> bool:
        """
        Create a custom policy template
        
        Args:
            policy_name: Name for the custom policy
            description: Policy description
            rules: List of rule templates
            settings: Policy settings
            
        Returns:
            Success status
        """
        try:
            custom_policy = PolicyTemplate(policy_name, description, PolicyLevel.STANDARD)
            
            for rule_data in rules:
                custom_policy.add_rule_template(rule_data)
            
            custom_policy.set_settings(settings)
            
            self.policy_templates[policy_name] = custom_policy
            logger.info(f"Created custom policy: {policy_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating custom policy: {e}")
            return False
    
    def modify_policy_rule(self, policy_name: str, rule_id: str, modifications: Dict[str, Any]) -> bool:
        """
        Modify a rule within a policy template
        
        Args:
            policy_name: Policy template name
            rule_id: Rule ID to modify
            modifications: Dictionary of modifications to apply
            
        Returns:
            Success status
        """
        if policy_name not in self.policy_templates:
            logger.error(f"Policy not found: {policy_name}")
            return False
        
        try:
            policy = self.policy_templates[policy_name]
            
            # Find and modify the rule
            for rule_template in policy.rules:
                if rule_template['rule_id'] == rule_id:
                    rule_template.update(modifications)
                    logger.info(f"Modified rule {rule_id} in policy {policy_name}")
                    
                    # If this policy is active, update the rule engine
                    if self.active_policy == policy_name:
                        self.apply_policy(policy_name)
                    
                    return True
            
            logger.warning(f"Rule {rule_id} not found in policy {policy_name}")
            return False
            
        except Exception as e:
            logger.error(f"Error modifying rule: {e}")
            return False
    
    def get_policy_settings(self, policy_name: str) -> Optional[Dict[str, Any]]:
        """Get settings for a specific policy"""
        if policy_name in self.policy_templates:
            return self.policy_templates[policy_name].settings.copy()
        return None
    
    def update_policy_settings(self, policy_name: str, settings: Dict[str, Any]) -> bool:
        """Update settings for a policy"""
        if policy_name not in self.policy_templates:
            return False
        
        self.policy_templates[policy_name].settings.update(settings)
        logger.info(f"Updated settings for policy: {policy_name}")
        return True
    
    def get_active_policy(self) -> Optional[str]:
        """Get the currently active policy"""
        return self.active_policy
    
    def list_policies(self) -> List[Dict[str, Any]]:
        """List all available policy templates"""
        return [
            {
                'name': name,
                'description': policy.description,
                'level': policy.level.value,
                'rules_count': len(policy.rules),
                'is_active': name == self.active_policy
            }
            for name, policy in self.policy_templates.items()
        ]
    
    def get_policy_details(self, policy_name: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a policy"""
        if policy_name in self.policy_templates:
            return self.policy_templates[policy_name].to_dict()
        return None
    
    def export_policy(self, policy_name: str, file_path: str) -> bool:
        """Export a policy template to JSON file"""
        if policy_name not in self.policy_templates:
            return False
        
        try:
            policy_data = self.policy_templates[policy_name].to_dict()
            
            with open(file_path, 'w') as f:
                json.dump(policy_data, f, indent=2)
            
            logger.info(f"Exported policy {policy_name} to {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting policy: {e}")
            return False
    
    def import_policy(self, file_path: str) -> bool:
        """Import a policy template from JSON file"""
        try:
            with open(file_path, 'r') as f:
                policy_data = json.load(f)
            
            policy = PolicyTemplate(
                policy_data['name'],
                policy_data['description'],
                PolicyLevel(policy_data['level'])
            )
            
            for rule_data in policy_data['rules']:
                policy.add_rule_template(rule_data)
            
            policy.set_settings(policy_data['settings'])
            
            self.policy_templates[policy_data['name']] = policy
            logger.info(f"Imported policy: {policy_data['name']}")
            return True
            
        except Exception as e:
            logger.error(f"Error importing policy: {e}")
            return False
    
    def get_recommended_policy(self, environment_type: str, 
                              security_level: str) -> Optional[str]:
        """
        Get recommended policy based on environment and security requirements
        
        Args:
            environment_type: 'office', 'school', 'hospital', 'warehouse', etc.
            security_level: 'low', 'medium', 'high', 'critical'
            
        Returns:
            Recommended policy name
        """
        recommendations = {
            ('office', 'low'): 'minimal_security',
            ('office', 'medium'): 'standard_security',
            ('office', 'high'): 'strict_security',
            ('office', 'critical'): 'maximum_security',
            
            ('school', 'low'): 'standard_security',
            ('school', 'medium'): 'standard_security',
            ('school', 'high'): 'strict_security',
            ('school', 'critical'): 'maximum_security',
            
            ('hospital', 'low'): 'standard_security',
            ('hospital', 'medium'): 'strict_security',
            ('hospital', 'high'): 'strict_security',
            ('hospital', 'critical'): 'maximum_security',
            
            ('warehouse', 'low'): 'minimal_security',
            ('warehouse', 'medium'): 'standard_security',
            ('warehouse', 'high'): 'strict_security',
            ('warehouse', 'critical'): 'strict_security'
        }
        
        return recommendations.get((environment_type.lower(), security_level.lower()))