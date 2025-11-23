"""
Utility functions for port management on Windows and Linux
"""

import socket
import sys
import subprocess
import logging

logger = logging.getLogger(__name__)


def is_port_in_use(host: str, port: int) -> bool:
    """
    Check if a port is currently in use.
    
    Args:
        host: Host address
        port: Port number
        
    Returns:
        True if port is in use, False otherwise
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            result = s.connect_ex((host, port))
            return result == 0
    except Exception:
        return False


def find_process_using_port(port: int) -> list:
    """
    Find processes using a specific port.
    
    Args:
        port: Port number
        
    Returns:
        List of process IDs using the port
    """
    pids = []
    
    try:
        if sys.platform == "win32":
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            for line in result.stdout.split('\n'):
                if f":{port}" in line and "LISTENING" in line:
                    parts = line.split()
                    if len(parts) > 0:
                        try:
                            pid = int(parts[-1])
                            if pid > 0:
                                pids.append(pid)
                        except (ValueError, IndexError):
                            pass
        else:
            try:
                result = subprocess.run(
                    ["lsof", "-ti", f":{port}"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                for pid_str in result.stdout.strip().split('\n'):
                    if pid_str:
                        try:
                            pids.append(int(pid_str))
                        except ValueError:
                            pass
            except FileNotFoundError:
                result = subprocess.run(
                    ["netstat", "-tlnp"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                for line in result.stdout.split('\n'):
                    if f":{port}" in line:
                        parts = line.split()
                        for part in parts:
                            if '/' in part:
                                try:
                                    pid = int(part.split('/')[0])
                                    pids.append(pid)
                                except (ValueError, IndexError):
                                    pass
    except Exception as e:
        logger.warning(f"Error finding process using port {port}: {e}")
    
    return list(set(pids))  # Remove duplicates


def kill_process(pid: int) -> bool:
    """
    Kill a process by PID.
    
    Args:
        pid: Process ID
        
    Returns:
        True if successful, False otherwise
    """
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], 
                         capture_output=True, timeout=5)
        else:
            subprocess.run(["kill", "-9", str(pid)], 
                         capture_output=True, timeout=5)
        return True
    except Exception as e:
        logger.error(f"Error killing process {pid}: {e}")
        return False


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python port_utils.py <port> [--kill]")
        sys.exit(1)
    
    try:
        port = int(sys.argv[1])
        kill = "--kill" in sys.argv
        
        print(f"Checking port {port}...")
        pids = find_process_using_port(port)
        
        if pids:
            print(f"Found {len(pids)} process(es) using port {port}:")
            for pid in pids:
                print(f"  PID: {pid}")
            
            if kill:
                print("\nKilling processes...")
                for pid in pids:
                    if kill_process(pid):
                        print(f"  Killed PID {pid}")
                    else:
                        print(f"  Failed to kill PID {pid}")
        else:
            print(f"Port {port} is not in use.")
            
    except ValueError:
        print(f"Invalid port number: {sys.argv[1]}")
        sys.exit(1)

