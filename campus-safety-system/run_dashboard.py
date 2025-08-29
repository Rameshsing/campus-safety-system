"""
Campus Safety System - Main Runner
"""

import sys
import subprocess
from pathlib import Path

def main():
    """Run the campus safety system"""
    project_root = Path(__file__).parent
    script_path = project_root / "scripts" / "run_system.py"
    
    if not script_path.exists():
        print("❌ System script not found!")
        print("Please ensure all files are in place.")
        return 1
    
    print("🛡️  Starting Campus Safety System...")
    
    try:
        # Run the actual system script
        subprocess.run([sys.executable, str(script_path)] + sys.argv[1:])
        return 0
    except KeyboardInterrupt:
        print("\n🛑 System stopped by user")
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
    """
Campus Safety System - Main Runner
"""

import sys
import subprocess
from pathlib import Path

def main():
    """Run the campus safety system"""
    project_root = Path(__file__).parent
    script_path = project_root / "scripts" / "run_system.py"
    
    if not script_path.exists():
        print("❌ System script not found!")
        print("Please ensure all files are in place.")
        return 1
    
    print("🛡️  Starting Campus Safety System...")
    
    try:
        # Run the actual system script
        subprocess.run([sys.executable, str(script_path)] + sys.argv[1:])
        return 0
    except KeyboardInterrupt:
        print("\n🛑 System stopped by user")
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())