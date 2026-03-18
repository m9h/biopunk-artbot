"""Timelapse capture and GIF generation.

Captures periodic frames from a camera device during a job, then assembles
them into an animated GIF using Pillow.
"""

import os
import threading


class TimelapseWorker:
    """Manages background frame capture and GIF generation for jobs."""

    def __init__(self, app=None):
        self._captures = {}  # job_id -> (thread, stop_event, output_dir)
        self._app = app

    def start_capture(self, job_id, camera_device, interval_seconds=60):
        """Start periodic frame capture in a background thread.

        Args:
            job_id: ID of the job being timelapsed.
            camera_device: Object with a camera_frame() method that returns JPEG bytes.
            interval_seconds: Seconds between frame captures.
        """
        output_dir = os.path.join('uploads', 'timelapses', str(job_id))
        os.makedirs(output_dir, exist_ok=True)

        stop_event = threading.Event()
        t = threading.Thread(
            target=self._capture_loop,
            args=(job_id, camera_device, output_dir, interval_seconds, stop_event),
            daemon=True,
        )
        self._captures[job_id] = (t, stop_event, output_dir)
        t.start()

    def stop_capture(self, job_id):
        """Stop capture and generate GIF.

        Args:
            job_id: ID of the job to stop capturing.

        Returns:
            Path to the generated GIF, or None if no frames were captured.
        """
        if job_id not in self._captures:
            return None
        thread, stop_event, output_dir = self._captures.pop(job_id)
        stop_event.set()
        thread.join(timeout=10)
        return self.generate_gif(output_dir)

    def _capture_loop(self, job_id, camera_device, output_dir, interval, stop_event):
        """Capture frames at regular intervals until stopped."""
        frame_num = 0
        while not stop_event.is_set():
            try:
                frame = camera_device.camera_frame()
                if frame:
                    path = os.path.join(output_dir, f'frame_{frame_num:04d}.jpg')
                    with open(path, 'wb') as f:
                        f.write(frame)
                    frame_num += 1
            except Exception:
                pass  # skip failed frames
            stop_event.wait(interval)

    def generate_gif(self, frame_dir, duration=200):
        """Generate animated GIF from captured frames using Pillow.

        Args:
            frame_dir: Directory containing JPEG frame files.
            duration: Milliseconds per frame in the GIF.

        Returns:
            Path to the generated GIF, or None if no frames found.
        """
        try:
            from PIL import Image
        except ImportError:
            return None

        frames = sorted(
            [
                os.path.join(frame_dir, f)
                for f in os.listdir(frame_dir)
                if f.endswith('.jpg')
            ]
        )
        if not frames:
            return None

        images = [Image.open(f) for f in frames]
        output_path = os.path.join(frame_dir, 'timelapse.gif')
        images[0].save(
            output_path,
            save_all=True,
            append_images=images[1:],
            duration=duration,
            loop=0,
        )
        for img in images:
            img.close()
        return output_path
