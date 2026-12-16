import threading
import requests
import os
import time
from datetime import datetime

class DownloadChunk:

    def __init__(self, chunk_id, start_byte, end_byte, url, chunk_dir):
        self.chunk_id = chunk_id
        self.start_byte = start_byte
        self.end_byte = end_byte
        self.url = url
        self.chunk_dir = chunk_dir
        self.downloaded_bytes = 0
        self.total_bytes = end_byte - start_byte + 1
        self.status = "pending"
        self.error_message = None
        self.start_time = None
        self.end_time = None
        self.speed_mbps = 0
        
    def get_progress(self):
        if self.total_bytes > 0:
            return (self.downloaded_bytes / self.total_bytes) * 100
        return 0
    
    def get_speed(self):
        if self.start_time and self.downloaded_bytes > 0:
            elapsed = time.time() - self.start_time
            if elapsed > 0:
                return (self.downloaded_bytes / (1024 * 1024)) / elapsed
        return 0


class ParallelDownloader:
    
    def __init__(self, url, num_threads, download_dir="downloads", chunk_dir="chunks"):
        self.url = url
        self.num_threads = num_threads
        self.download_dir = download_dir
        self.chunk_dir = chunk_dir
        self.file_size = 0
        self.total_downloaded_bytes = 0
        self.lock = threading.Lock()
        self.chunks = []
        self.active_threads = 0
        self.completed_chunks = 0
        self.failed_chunks = 0
        
        self.is_paused = False
        self.is_cancelled = False
        self.pause_condition = threading.Condition()
        
        self.start_time = None
        self.end_time = None
        
        self.progress_callback = None
        self.chunk_progress_callback = None
        self.completion_callback = None
        self.error_callback = None
        
        os.makedirs(download_dir, exist_ok=True)
        os.makedirs(chunk_dir, exist_ok=True)
    
    def set_callbacks(self, progress_callback=None, chunk_progress_callback=None, 
                      completion_callback=None, error_callback=None):
        self.progress_callback = progress_callback
        self.chunk_progress_callback = chunk_progress_callback
        self.completion_callback = completion_callback
        self.error_callback = error_callback
    
    def get_file_size(self):
        try:
            response = requests.head(self.url, allow_redirects=True, timeout=10)
            if response.status_code == 200:
                self.file_size = int(response.headers.get('content-length', 0))
                
                accepts_ranges = response.headers.get('accept-ranges', '').lower()
                if accepts_ranges != 'bytes':
                    print(f"Warning: Server may not support range requests. Accept-Ranges: {accepts_ranges}")
                
                return self.file_size
            else:
                headers = {'Range': 'bytes=0-0'}
                response = requests.get(self.url, headers=headers, timeout=10)
                if response.status_code == 206:  # Partial content
                    content_range = response.headers.get('content-range', '')
                    if '/' in content_range:
                        self.file_size = int(content_range.split('/')[-1])
                        return self.file_size
                raise Exception(f"Server returned status {response.status_code}")
                
        except Exception as e:
            if self.error_callback:
                self.error_callback(f"Failed to get file info: {str(e)}")
            raise e
    
    def calculate_chunks(self):
        chunk_size = self.file_size // self.num_threads
        self.chunks = []
        
        for i in range(self.num_threads):
            start = i * chunk_size
            end = start + chunk_size - 1 if i < self.num_threads - 1 else self.file_size - 1
            
            if start >= self.file_size:
                break
                
            chunk = DownloadChunk(i, start, end, self.url, self.chunk_dir)
            self.chunks.append(chunk)
        
        self.num_threads = len(self.chunks)
        return self.chunks
    
    def download_chunk(self, chunk):
        chunk.status = "downloading"
        chunk.start_time = time.time()
        
        try:
            headers = {'Range': f'bytes={chunk.start_byte}-{chunk.end_byte}'}
            response = requests.get(self.url, headers=headers, stream=True, timeout=30)
            
            if response.status_code not in (200, 206):
                raise Exception(f"HTTP {response.status_code}")
            
            chunk_file = os.path.join(self.chunk_dir, f"chunk_{chunk.chunk_id}.part")
            
            with open(chunk_file, 'wb') as f:
                for data in response.iter_content(chunk_size=8192):
                    with self.pause_condition:
                        while self.is_paused and not self.is_cancelled:
                            self.pause_condition.wait()
                        if self.is_cancelled:
                            chunk.status = "cancelled"
                            return False
                    
                    f.write(data)
                    chunk.downloaded_bytes += len(data)
                    
                    with self.lock:
                        self.total_downloaded_bytes += len(data)
                        if self.progress_callback:
                            self.progress_callback(self.get_progress())
                        if self.chunk_progress_callback:
                            chunk.speed_mbps = chunk.get_speed()
                            self.chunk_progress_callback(chunk)
            
            chunk.end_time = time.time()
            chunk.status = "completed"
            
            with self.lock:
                self.completed_chunks += 1
            
            return True
            
        except Exception as e:
            chunk.status = "failed"
            chunk.error_message = str(e)
            with self.lock:
                self.failed_chunks += 1
            
            if self.error_callback:
                self.error_callback(f"Chunk {chunk.chunk_id}: {str(e)}")
            return False
    
    def get_progress(self):
        if self.file_size > 0:
            return (self.total_downloaded_bytes / self.file_size) * 100
        return 0
    
    def get_speed(self):
        if self.start_time:
            elapsed = time.time() - self.start_time
            if elapsed > 0:
                return (self.total_downloaded_bytes / (1024 * 1024)) / elapsed
        return 0
    
    def get_estimated_time(self):
        speed = self.get_speed()
        if speed > 0:
            remaining_bytes = self.file_size - self.total_downloaded_bytes
            return remaining_bytes / (speed * 1024 * 1024)
        return 0
    
    def download(self):
        try:
            self.start_time = time.time()
            
            self.get_file_size()
            
            if self.file_size == 0:
                raise Exception("File size is 0 or cannot be determined")
            
            self.calculate_chunks()
            
            threads = []
            for chunk in self.chunks:
                thread = threading.Thread(target=self.download_chunk, args=(chunk,))
                thread.daemon = True
                thread.start()
                threads.append(thread)
                with self.lock:
                    self.active_threads += 1
            
            for thread in threads:
                thread.join()
            
            self.end_time = time.time()
            
            if self.failed_chunks > 0:
                raise Exception(f"{self.failed_chunks} chunks failed to download")
            
            if self.is_cancelled:
                return False
            
            from merger import FileMerger
            merger = FileMerger(self.chunk_dir, self.download_dir)
            
            def merge_progress(progress):
                if self.progress_callback:
                    merge_percent = 90 + (progress * 0.1)
                    self.progress_callback(merge_percent)
            
            output_file = merger.merge_chunks(
                len(self.chunks), 
                self.get_filename_from_url(),
                merge_progress
            )
            
            if self.completion_callback:
                elapsed = self.end_time - self.start_time
                avg_speed = (self.file_size / (1024 * 1024)) / elapsed
                self.completion_callback(output_file, self.file_size, elapsed, avg_speed)
            
            return True
            
        except Exception as e:
            if self.error_callback:
                self.error_callback(str(e))
            return False
    
    def get_filename_from_url(self):
        filename = self.url.split('/')[-1]
        if not filename or '.' not in filename:
            filename = f"downloaded_file_{int(time.time())}"
        filename = filename.split('?')[0]
        return filename
    
    def pause(self):
        self.is_paused = True
    
    def resume(self):
        with self.pause_condition:
            self.is_paused = False
            self.pause_condition.notify_all()
    
    def cancel(self):
        self.is_cancelled = True
        with self.pause_condition:
            self.is_paused = False
            self.pause_condition.notify_all()
    
    def cleanup(self):
        import shutil
        if os.path.exists(self.chunk_dir):
            shutil.rmtree(self.chunk_dir)
            os.makedirs(self.chunk_dir, exist_ok=True)
    
    def get_chunk_status(self):
        return [
            {
                'id': c.chunk_id,
                'status': c.status,
                'progress': c.get_progress(),
                'speed': c.get_speed(),
                'error': c.error_message
            }
            for c in self.chunks
        ]