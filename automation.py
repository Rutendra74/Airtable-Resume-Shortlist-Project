import subprocess

def run_script(script_name):
    print(f"Running {script_name}...")
    result = subprocess.run(
        ["python", script_name],
        capture_output=True,
        text=True
    )
    print(result.stdout)
    if result.returncode != 0:
        print(f"Error in {script_name}:\n{result.stderr}")
        exit(1)

def automate_pipeline():
    
    run_script("compressed.py")
    run_script("decompressed.py")
    run_script("shortlist.py")
    
    print("Automation pipeline completed successfully.")

if __name__ == "__main__":
    automate_pipeline()
