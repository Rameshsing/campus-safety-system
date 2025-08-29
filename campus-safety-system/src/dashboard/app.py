"""
Streamlit dashboard for Campus Safety System
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import logging
import sys
import os
from typing import Dict, List, Any

# Add parent directory to path to import our modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

try:
    from src.main import CampusSafetySystem
    from src.storage.database import DatabaseManager
    from src.rules.rule_engine import RuleEngine
    from src.rules.policies import PolicyManager
except ImportError as e:
    st.error(f"Import error: {e}")
    st.stop()

logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="Campus Safety Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)


def create_dashboard_app():
    """Create and run the Streamlit dashboard"""
    
    # Initialize session state
    if 'system' not in st.session_state:
        st.session_state.system = None
        st.session_state.db_manager = DatabaseManager()
        st.session_state.rule_engine = RuleEngine()
        st.session_state.policy_manager = PolicyManager(st.session_state.rule_engine)
    
    # Sidebar
    st.sidebar.title("🛡️ Campus Safety")
    
    # Navigation
    page = st.sidebar.selectbox(
        "Navigate to:",
        ["Dashboard", "Live Monitoring", "Incidents", "Rules & Policies", 
         "Settings", "System Status"]
    )
    
    # Main content based on selected page
    if page == "Dashboard":
        show_dashboard()
    elif page == "Live Monitoring":
        show_live_monitoring()
    elif page == "Incidents":
        show_incidents()
    elif page == "Rules & Policies":
        show_rules_and_policies()
    elif page == "Settings":
        show_settings()
    elif page == "System Status":
        show_system_status()


def show_dashboard():
    """Main dashboard overview"""
    st.title("🛡️ Campus Safety Dashboard")
    
    # Get recent data
    db_manager = st.session_state.db_manager
    
    # Quick stats
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        # Total incidents (last 24 hours)
        incidents_24h = len(db_manager.search_incidents(
            start_date=datetime.now() - timedelta(days=1),
            limit=1000
        ))
        st.metric("Incidents (24h)", incidents_24h)
    
    with col2:
        # Active cameras (placeholder)
        active_cameras = 3  # This would come from system status
        st.metric("Active Cameras", active_cameras)
    
    with col3:
        # System uptime (placeholder)
        uptime = "99.2%"
        st.metric("System Uptime", uptime)
    
    with col4:
        # Average response time (placeholder)
        response_time = "2.3s"
        st.metric("Avg Response Time", response_time)
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Incidents by Hour")
        
        # Generate sample data for the last 24 hours
        hours = pd.date_range(
            start=datetime.now() - timedelta(hours=23),
            end=datetime.now(),
            freq='H'
        )
        
        incident_counts = [max(0, int(np.random.poisson(1.5))) for _ in hours]
        
        df = pd.DataFrame({
            'Hour': hours,
            'Incidents': incident_counts
        })
        
        fig = px.line(df, x='Hour', y='Incidents', 
                     title="Incident Frequency Over Time")
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("📈 Incident Types")
        
        # Sample incident type data
        incident_types = ['Person Detection', 'Violence', 'Crowd', 'Loitering', 'Unknown Face']
        type_counts = [12, 2, 5, 8, 3]
        
        fig = px.pie(values=type_counts, names=incident_types,
                    title="Distribution of Incident Types")
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Recent incidents
    st.subheader("🚨 Recent Incidents")
    
    recent_incidents = db_manager.search_incidents(limit=10)
    
    if recent_incidents:
        # Convert to DataFrame for display
        df_incidents = pd.DataFrame(recent_incidents)
        
        # Select relevant columns
        display_cols = ['incident_id', 'camera_id', 'event_type', 'priority', 'timestamp', 'resolved']
        df_display = df_incidents[display_cols].copy()
        
        # Format timestamp
        df_display['timestamp'] = pd.to_datetime(df_display['timestamp']).dt.strftime('%Y-%m-%d %H:%M:%S')
        
        st.dataframe(df_display, use_container_width=True)
    else:
        st.info("No recent incidents found.")


def show_live_monitoring():
    """Live monitoring view"""
    st.title("📹 Live Monitoring")
    
    # Camera status
    st.subheader("Camera Status")
    
    # Placeholder camera data
    cameras = [
        {"id": "cam_01", "name": "Main Entrance", "status": "Online", "fps": 30},
        {"id": "cam_02", "name": "Lab Area", "status": "Online", "fps": 25},
        {"id": "cam_03", "name": "Cafeteria", "status": "Offline", "fps": 0}
    ]
    
    cols = st.columns(len(cameras))
    
    for i, camera in enumerate(cameras):
        with cols[i]:
            status_color = "🟢" if camera["status"] == "Online" else "🔴"
            st.metric(
                f"{status_color} {camera['name']}", 
                camera["status"],
                f"{camera['fps']} FPS" if camera["fps"] > 0 else "No signal"
            )
    
    # Live detection results (placeholder)
    st.subheader("🔍 Live Detections")
    
    if st.button("▶️ Start Monitoring"):
        st.info("Live monitoring would start here. In a real implementation, this would show live camera feeds and detection results.")
    
    # Detection log
    st.subheader("📝 Detection Log")
    
    # Placeholder detection data
    detection_log = [
        {"Time": "2024-01-15 10:30:25", "Camera": "cam_01", "Detection": "Person detected", "Confidence": 0.85},
        {"Time": "2024-01-15 10:29:45", "Camera": "cam_03", "Detection": "Crowd formation", "Confidence": 0.72},
        {"Time": "2024-01-15 10:28:12", "Camera": "cam_02", "Detection": "Face recognized: John Doe", "Confidence": 0.91}
    ]
    
    st.dataframe(pd.DataFrame(detection_log), use_container_width=True)


def show_incidents():
    """Incident management view"""
    st.title("🚨 Incident Management")
    
    db_manager = st.session_state.db_manager
    
    # Filters
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        camera_filter = st.selectbox("Camera", ["All", "cam_01", "cam_02", "cam_03"])
    
    with col2:
        event_filter = st.selectbox("Event Type", ["All", "person_detected", "violence_detected", "crowd_detected"])
    
    with col3:
        priority_filter = st.selectbox("Priority", ["All", "low", "medium", "high", "critical"])
    
    with col4:
        status_filter = st.selectbox("Status", ["All", "Open", "Resolved"])
    
    # Date range
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start Date", datetime.now() - timedelta(days=7))
    with col2:
        end_date = st.date_input("End Date", datetime.now())
    
    # Apply filters and get incidents
    camera_id = None if camera_filter == "All" else camera_filter
    event_type = None if event_filter == "All" else event_filter
    priority = None if priority_filter == "All" else priority_filter
    resolved = None if status_filter == "All" else (status_filter == "Resolved")
    
    incidents = db_manager.search_incidents(
        camera_id=camera_id,
        event_type=event_type,
        priority=priority,
        start_date=datetime.combine(start_date, datetime.min.time()),
        end_date=datetime.combine(end_date, datetime.max.time()),
        resolved=resolved,
        limit=100
    )
    
    st.subheader(f"Found {len(incidents)} incidents")
    
    if incidents:
        # Convert to DataFrame
        df = pd.DataFrame(incidents)
        
        # Display incidents
        for incident in incidents:
            with st.expander(f"🚨 {incident['incident_id']} - {incident['event_type']} [{incident['priority'].upper()}]"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Camera:** {incident['camera_id']}")
                    st.write(f"**Time:** {incident['timestamp']}")
                    st.write(f"**Priority:** {incident['priority']}")
                    st.write(f"**Status:** {'Resolved' if incident['resolved'] else 'Open'}")
                
                with col2:
                    if incident['description']:
                        st.write(f"**Description:** {incident['description']}")
                    
                    # Action buttons
                    if not incident['resolved']:
                        if st.button(f"✅ Resolve {incident['incident_id']}", key=f"resolve_{incident['incident_id']}"):
                            success = db_manager.resolve_incident(
                                incident['incident_id'], 
                                "Dashboard User",
                                "Resolved via dashboard"
                            )
                            if success:
                                st.success("Incident resolved!")
                                st.rerun()


def show_rules_and_policies():
    """Rules and policies management"""
    st.title("⚙️ Rules & Policies")
    
    rule_engine = st.session_state.rule_engine
    policy_manager = st.session_state.policy_manager
    
    # Tabs
    tab1, tab2, tab3 = st.tabs(["Active Rules", "Policies", "Rule Statistics"])
    
    with tab1:
        st.subheader("📋 Active Rules")
        
        rules = rule_engine.list_rules()
        
        if rules:
            for rule in rules:
                with st.expander(f"{'✅' if rule['enabled'] else '❌'} {rule['name']} [{rule['priority'].upper()}]"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write(f"**Rule ID:** {rule['rule_id']}")
                        st.write(f"**Priority:** {rule['priority']}")
                        st.write(f"**Triggers:** {rule['trigger_count']}")
                    
                    with col2:
                        if st.button(f"{'Disable' if rule['enabled'] else 'Enable'}", 
                                   key=f"toggle_{rule['rule_id']}"):
                            if rule['enabled']:
                                rule_engine.disable_rule(rule['rule_id'])
                            else:
                                rule_engine.enable_rule(rule['rule_id'])
                            st.rerun()
        else:
            st.info("No rules configured. Consider applying a policy template.")
    
    with tab2:
        st.subheader("📚 Security Policies")
        
        policies = policy_manager.list_policies()
        active_policy = policy_manager.get_active_policy()
        
        # Policy selection
        policy_names = [p['name'] for p in policies]
        selected_policy = st.selectbox("Apply Policy Template:", policy_names)
        
        if st.button("Apply Selected Policy"):
            success = policy_manager.apply_policy(selected_policy)
            if success:
                st.success(f"Applied policy: {selected_policy}")
                st.rerun()
        
        # Show policy details
        if policies:
            for policy in policies:
                is_active = policy['name'] == active_policy
                status = "🔵 ACTIVE" if is_active else ""
                
                with st.expander(f"{policy['name']} - {policy['level'].title()} {status}"):
                    st.write(f"**Description:** {policy['description']}")
                    st.write(f"**Security Level:** {policy['level']}")
                    st.write(f"**Rules Count:** {policy['rules_count']}")
    
    with tab3:
        st.subheader("📊 Rule Statistics")
        
        stats = rule_engine.get_rule_statistics()
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Rules", stats['total_rules'])
        
        with col2:
            st.metric("Enabled Rules", stats['enabled_rules'])
        
        with col3:
            st.metric("Trigger Rate", f"{stats['trigger_rate']:.2%}")


def show_settings():
    """System settings"""
    st.title("⚙️ System Settings")
    
    # Camera configuration
    st.subheader("📹 Camera Configuration")
    
    # Placeholder camera settings
    with st.expander("Camera Settings"):
        st.slider("Detection Confidence Threshold", 0.0, 1.0, 0.5)
        st.slider("Face Recognition Threshold", 0.0, 1.0, 0.7)
        st.checkbox("Enable Violence Detection", True)
        st.checkbox("Enable Crowd Analysis", True)
    
    # Notification settings
    st.subheader("📧 Notification Settings")
    
    with st.expander("Email Configuration"):
        st.text_input("SMTP Server", "smtp.gmail.com")
        st.number_input("SMTP Port", value=587)
        st.text_input("Username", "")
        st.text_input("Password", type="password")
        
        if st.button("Test Email Connection"):
            st.info("Email test would be performed here")
    
    with st.expander("SMS Configuration"):
        st.text_input("Twilio Account SID", "")
        st.text_input("Twilio Auth Token", type="password")
        st.text_input("From Phone Number", "+1234567890")
        
        if st.button("Test SMS"):
            st.info("SMS test would be performed here")
    
    # Storage settings
    st.subheader("💾 Storage Settings")
    
    with st.expander("File Management"):
        st.slider("Max Storage (GB)", 1, 100, 10)
        st.slider("Retention Period (Days)", 7, 365, 90)
        st.checkbox("Auto Cleanup", True)


def show_system_status():
    """System status and diagnostics"""
    st.title("🖥️ System Status")
    
    # System health
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("CPU Usage", "45%", "2%")
    
    with col2:
        st.metric("Memory Usage", "2.1 GB", "0.1 GB")
    
    with col3:
        st.metric("Disk Usage", "25%", "-1%")
    
    # Component status
    st.subheader("📊 Component Status")
    
    components = [
        {"name": "Video Processing", "status": "Running", "uptime": "2 days"},
        {"name": "Rule Engine", "status": "Running", "uptime": "2 days"},
        {"name": "Database", "status": "Running", "uptime": "5 days"},
        {"name": "Email Service", "status": "Connected", "uptime": "1 day"},
        {"name": "SMS Service", "status": "Disconnected", "uptime": "0 days"}
    ]
    
    df_components = pd.DataFrame(components)
    st.dataframe(df_components, use_container_width=True)
    
    # Logs
    st.subheader("📝 System Logs")
    
    log_sample = [
        "2024-01-15 10:30:25 INFO - Person detector initialized",
        "2024-01-15 10:30:20 INFO - Camera cam_01 connected successfully",
        "2024-01-15 10:30:15 WARNING - SMS service connection failed",
        "2024-01-15 10:30:10 INFO - Rule engine started with 5 rules",
        "2024-01-15 10:30:05 INFO - Database connection established"
    ]
    
    for log_entry in log_sample:
        st.text(log_entry)


# Import numpy for sample data generation
try:
    import numpy as np
except ImportError:
    st.error("NumPy not installed. Please install with: pip install numpy")


if __name__ == "__main__":
    create_dashboard_app()