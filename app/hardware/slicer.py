"""OrcaSlicer CLI wrapper — STL to gcode for Replistruder 4."""

import subprocess
import os


class Slicer:
    """Wraps OrcaSlicer CLI for bioprint slicing."""

    def __init__(self, app=None):
        self._profiles_dir = os.path.join(os.path.dirname(__file__), 'profiles')

    def slice(self, stl_path, output_path, profile='replistruder-default'):
        """Slice an STL file to gcode using OrcaSlicer CLI.

        Args:
            stl_path: Path to input STL file.
            output_path: Path for output gcode file.
            profile: Name of slicer profile in profiles/ directory.

        Returns:
            True if slicing succeeded, False otherwise.
        """
        profile_path = os.path.join(self._profiles_dir, f'{profile}.json')
        if not os.path.exists(profile_path):
            raise FileNotFoundError(f'Slicer profile not found: {profile_path}')

        try:
            result = subprocess.run(
                ['orca-slicer', '--slice', '0',
                 '--load', profile_path,
                 '--output', output_path,
                 stl_path],
                capture_output=True, text=True, timeout=300,
            )
            return result.returncode == 0
        except FileNotFoundError:
            raise RuntimeError('orca-slicer not found in PATH')

    def available_profiles(self):
        """List available slicer profiles."""
        profiles = []
        if os.path.isdir(self._profiles_dir):
            for f in os.listdir(self._profiles_dir):
                if f.endswith('.json'):
                    profiles.append(f[:-5])
        return profiles
