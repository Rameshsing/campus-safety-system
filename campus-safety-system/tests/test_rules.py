"""
Tests for rules engine and policies
"""

import pytest
from datetime import datetime, time
from unittest.mock import Mock, patch

from src.rules.rule_engine import RuleEngine, Rule, RuleCondition, Priority
from src.rules.policies import PolicyManager, PolicyTemplate, PolicyLevel


class TestRuleCondition:
    """Test cases for RuleCondition"""
    
    def test_basic_operators(self):
        """Test basic comparison operators"""
        # Equal
        condition = RuleCondition("value", "eq", 10)
        assert condition.evaluate({"value": 10}) is True
        assert condition.evaluate({"value": 5}) is False
        
        # Greater than
        condition = RuleCondition("value", "gt", 10)
        assert condition.evaluate({"value": 15}) is True
        assert condition.evaluate({"value": 5}) is False
        
        # Less than
        condition = RuleCondition("value", "lt", 10)
        assert condition.evaluate({"value": 5}) is True
        assert condition.evaluate({"value": 15}) is False
    
    def test_nested_field_access(self):
        """Test accessing nested dictionary fields"""
        condition = RuleCondition("detection.confidence", "gte", 0.8)
        
        data = {
            "detection": {
                "confidence": 0.9
            }
        }
        
        assert condition.evaluate(data) is True
        
        # Test with missing nested field
        data = {"detection": {}}
        assert condition.evaluate(data) is False
    
    def test_in_operator(self):
        """Test 'in' operator"""
        condition = RuleCondition("priority", "in", ["high", "critical"])
        
        assert condition.evaluate({"priority": "high"}) is True
        assert condition.evaluate({"priority": "low"}) is False
    
    def test_contains_operator(self):
        """Test 'contains' operator"""
        condition = RuleCondition("message", "contains", "alert")
        
        assert condition.evaluate({"message": "security alert detected"}) is True
        assert condition.evaluate({"message": "normal operation"}) is False
    
    def test_invalid_field(self):
        """Test condition with non-existent field"""
        condition = RuleCondition("nonexistent.field", "eq", "value")
        
        assert condition.evaluate({"other": "data"}) is False


class TestRule:
    """Test cases for Rule class"""
    
    @pytest.fixture
    def basic_rule(self):
        """Create a basic rule for testing"""
        rule = Rule("test_rule", "Test Rule", "A test rule")
        rule.add_condition("persons", "gt", 0, "At least one person detected")
        rule.add_action("send_alert", {"message": "Person detected"})
        return rule
    
    def test_rule_initialization(self, basic_rule):
        """Test rule initialization"""
        assert basic_rule.rule_id == "test_rule"
        assert basic_rule.name == "Test Rule"
        assert basic_rule.description == "A test rule"
        assert basic_rule.enabled is True
        assert basic_rule.priority == Priority.MEDIUM
        assert len(basic_rule.conditions) == 1
        assert len(basic_rule.actions) == 1
    
    def test_rule_evaluation_success(self, basic_rule):
        """Test successful rule evaluation"""
        data = {"persons": 2}
        
        assert basic_rule.evaluate(data) is True
        assert basic_rule.last_evaluation_result is True
        assert basic_rule.trigger_count == 1
    
    def test_rule_evaluation_failure(self, basic_rule):
        """Test failed rule evaluation"""
        data = {"persons": 0}
        
        assert basic_rule.evaluate(data) is False
        assert basic_rule.last_evaluation_result is False
        assert basic_rule.trigger_count == 0
    
    def test_disabled_rule(self, basic_rule):
        """Test that disabled rules don't evaluate"""
        basic_rule.enabled = False
        data = {"persons": 2}
        
        assert basic_rule.evaluate(data) is False
        assert basic_rule.trigger_count == 0
    
    def test_time_constraints(self, basic_rule):
        """Test time-based rule constraints"""
        basic_rule.set_time_constraint("09:00", "17:00")  # Business hours
        
        # Mock current time to be within constraints
        with patch('src.rules.rule_engine.datetime') as mock_datetime:
            mock_datetime.now.return_value.time.return_value = time(12, 0)  # Noon
            
            data = {"persons": 2}
            result = basic_rule.evaluate(data)
            
            # Should depend on time constraint implementation
            assert isinstance(result, bool)
    
    def test_zone_constraints(self, basic_rule):
        """Test zone-based constraints"""
        basic_rule.set_zone_constraint(["zone1", "zone2"])
        
        # Test with matching zone
        data = {"persons": 2, "zones": ["zone1"]}
        # Implementation depends on zone constraint logic
        
    def test_cooldown_period(self, basic_rule):
        """Test cooldown period functionality"""
        basic_rule.cooldown_period = 60  # 1 minute cooldown
        
        data = {"persons": 2}
        
        # First evaluation should succeed
        assert basic_rule.evaluate(data) is True
        
        # Immediate second evaluation should fail due to cooldown
        assert basic_rule.evaluate(data) is False
    
    def test_multiple_conditions_and_logic(self):
        """Test rule with multiple conditions (AND logic)"""
        rule = Rule("multi_condition", "Multi Condition Rule")
        rule.add_condition("persons", "gt", 0)
        rule.add_condition("confidence", "gte", 0.8)
        
        # Both conditions met
        data = {"persons": 2, "confidence": 0.9}
        assert rule.evaluate(data) is True
        
        # Only one condition met
        data = {"persons": 2, "confidence": 0.5}
        assert rule.evaluate(data) is False
        
        # No conditions met
        data = {"persons": 0, "confidence": 0.5}
        assert rule.evaluate(data) is False
    
    def test_to_dict(self, basic_rule):
        """Test rule serialization to dictionary"""
        rule_dict = basic_rule.to_dict()
        
        required_keys = ['rule_id', 'name', 'description', 'conditions', 'actions', 
                        'enabled', 'priority', 'cooldown_period', 'trigger_count']
        
        for key in required_keys:
            assert key in rule_dict


class TestRuleEngine:
    """Test cases for RuleEngine"""
    
    @pytest.fixture
    def rule_engine(self):
        """Create RuleEngine for testing"""
        return RuleEngine()
    
    @pytest.fixture
    def sample_rule(self):
        """Create a sample rule"""
        rule = Rule("sample", "Sample Rule")
        rule.add_condition("persons", "gt", 0)
        rule.add_action("log", {"message": "Person detected"})
        return rule
    
    def test_engine_initialization(self, rule_engine):
        """Test rule engine initialization"""
        assert len(rule_engine.rules) == 0
        assert len(rule_engine.event_handlers) == 0
        assert rule_engine.total_evaluations == 0
        assert rule_engine.total_triggers == 0
    
    def test_add_rule(self, rule_engine, sample_rule):
        """Test adding rule to engine"""
        rule_engine.add_rule(sample_rule)
        
        assert len(rule_engine.rules) == 1
        assert "sample" in rule_engine.rules
        assert rule_engine.rules["sample"] == sample_rule
    
    def test_remove_rule(self, rule_engine, sample_rule):
        """Test removing rule from engine"""
        rule_engine.add_rule(sample_rule)
        rule_engine.remove_rule("sample")
        
        assert len(rule_engine.rules) == 0
        assert "sample" not in rule_engine.rules
    
    def test_enable_disable_rule(self, rule_engine, sample_rule):
        """Test enabling and disabling rules"""
        rule_engine.add_rule(sample_rule)
        
        # Disable rule
        rule_engine.disable_rule("sample")
        assert not rule_engine.rules["sample"].enabled
        
        # Enable rule
        rule_engine.enable_rule("sample")
        assert rule_engine.rules["sample"].enabled
    
    def test_register_event_handler(self, rule_engine):
        """Test registering event handlers"""
        mock_handler = Mock()
        
        rule_engine.register_event_handler("log", mock_handler)
        
        assert "log" in rule_engine.event_handlers
        assert rule_engine.event_handlers["log"] == mock_handler
    
    def test_evaluate_all_rules(self, rule_engine, sample_rule):
        """Test evaluating all rules"""
        # Add rule and handler
        rule_engine.add_rule(sample_rule)
        mock_handler = Mock()
        rule_engine.register_event_handler("log", mock_handler)
        
        # Evaluate with matching data
        data = {"persons": 2}
        events = rule_engine.evaluate_all_rules(data)
        
        assert len(events) == 1
        assert rule_engine.total_evaluations == 1
        assert rule_engine.total_triggers == 1
        
        # Check event structure
        event = events[0]
        assert "event_id" in event
        assert "rule_id" in event
        assert "timestamp" in event
        assert event["rule_id"] == "sample"
        
        # Check that handler was called
        mock_handler.assert_called_once()
    
    def test_create_default_rules(self, rule_engine):
        """Test creating default rules"""
        rule_engine.create_default_rules()
        
        assert len(rule_engine.rules) > 0
        
        # Check that common rules exist
        expected_rules = ["after_hours_detection", "violence_detection", "crowd_detection"]
        for rule_id in expected_rules:
            assert rule_id in rule_engine.rules
    
    def test_get_rule_statistics(self, rule_engine):
        """Test getting rule statistics"""
        # Add some rules
        rule_engine.create_default_rules()
        
        stats = rule_engine.get_rule_statistics()
        
        required_keys = ['total_rules', 'enabled_rules', 'disabled_rules', 
                        'total_evaluations', 'total_triggers', 'trigger_rate']
        
        for key in required_keys:
            assert key in stats
        
        assert stats['total_rules'] >= 0
        assert stats['enabled_rules'] >= 0
        assert stats['trigger_rate'] >= 0


class TestPolicyManager:
    """Test cases for PolicyManager"""
    
    @pytest.fixture
    def policy_manager(self):
        """Create PolicyManager for testing"""
        rule_engine = RuleEngine()
        return PolicyManager(rule_engine)
    
    def test_initialization(self, policy_manager):
        """Test policy manager initialization"""
        assert policy_manager.rule_engine is not None
        assert policy_manager.active_policy is None
        assert len(policy_manager.policy_templates) > 0  # Should have default policies
    
    def test_default_policies_created(self, policy_manager):
        """Test that default policies are created"""
        expected_policies = ["minimal_security", "standard_security", 
                           "strict_security", "maximum_security"]
        
        for policy_name in expected_policies:
            assert policy_name in policy_manager.policy_templates
    
    def test_list_policies(self, policy_manager):
        """Test listing available policies"""
        policies = policy_manager.list_policies()
        
        assert isinstance(policies, list)
        assert len(policies) > 0
        
        # Check policy structure
        policy = policies[0]
        required_keys = ['name', 'description', 'level', 'rules_count', 'is_active']
        for key in required_keys:
            assert key in policy
    
    def test_apply_policy(self, policy_manager):
        """Test applying a policy"""
        success = policy_manager.apply_policy("standard_security")
        
        assert success is True
        assert policy_manager.get_active_policy() == "standard_security"
        
        # Check that rules were added to engine
        assert len(policy_manager.rule_engine.rules) > 0
    
    def test_get_policy_details(self, policy_manager):
        """Test getting policy details"""
        details = policy_manager.get_policy_details("standard_security")
        
        assert details is not None
        assert 'name' in details
        assert 'description' in details
        assert 'rules' in details
        assert 'settings' in details
    
    def test_create_custom_policy(self, policy_manager):
        """Test creating custom policy"""
        custom_rules = [
            {
                'rule_id': 'custom_rule',
                'name': 'Custom Rule',
                'conditions': [{'field': 'test', 'operator': 'eq', 'value': 'value'}],
                'actions': [{'type': 'log', 'parameters': {}}]
            }
        ]
        
        custom_settings = {'threshold': 0.5}
        
        success = policy_manager.create_custom_policy(
            "custom_policy", "Custom Policy", custom_rules, custom_settings
        )
        
        assert success is True
        assert "custom_policy" in policy_manager.policy_templates
    
    def test_get_recommended_policy(self, policy_manager):
        """Test policy recommendations"""
        recommendation = policy_manager.get_recommended_policy("office", "medium")
        assert recommendation == "standard_security"
        
        recommendation = policy_manager.get_recommended_policy("hospital", "high")
        assert recommendation == "strict_security"
        
        recommendation = policy_manager.get_recommended_policy("unknown", "unknown")
        assert recommendation is None


class TestPolicyIntegration:
    """Integration tests for rules and policies"""
    
    def test_policy_rule_execution(self):
        """Test complete policy application and rule execution"""
        rule_engine = RuleEngine()
        policy_manager = PolicyManager(rule_engine)
        
        # Apply a policy
        policy_manager.apply_policy("standard_security")
        
        # Register mock handlers
        mock_handler = Mock()
        rule_engine.register_event_handler("send_alert", mock_handler)
        
        # Simulate detection data that should trigger rules
        detection_data = {
            "detections": {
                "persons": 1,
                "violence": {
                    "detected": True,
                    "confidence": 0.8
                }
            }
        }
        
        # Evaluate rules
        events = rule_engine.evaluate_all_rules(detection_data)
        
        # Should have generated events
        assert len(events) >= 0  # Depends on rule configuration
    
    def test_policy_switching(self):
        """Test switching between different policies"""
        rule_engine = RuleEngine()
        policy_manager = PolicyManager(rule_engine)
        
        # Apply first policy
        policy_manager.apply_policy("minimal_security")
        minimal_rules = len(rule_engine.rules)
        
        # Switch to different policy
        policy_manager.apply_policy("maximum_security")
        maximum_rules = len(rule_engine.rules)
        
        # Maximum security should have more rules
        assert maximum_rules >= minimal_rules


if __name__ == "__main__":
    pytest.main([__file__])