import os
import threading

class FileMerger:
    
    def __init__(self, chunk_dir="chunks", output_dir="downloads"):

        self.chunk_dir = chunk_dir
        self.output_dir = output_dir
        self.lock = threading.Lock()
        
        os.makedirs(self.chunk_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)
    
    def merge_chunks(self, num_chunks, filename, progress_callback=None):

        output_path = os.path.join(self.output_dir, filename)
        
        try:
            with open(output_path, 'wb') as output_file:
                for i in range(num_chunks):
                    chunk_file = os.path.join(self.chunk_dir, f"chunk_{i}.part")
                    
                    if not os.path.exists(chunk_file):
                        raise Exception(f"Missing chunk {i}: {chunk_file}")
                    
                    with open(chunk_file, 'rb') as chunk:
                        chunk_data = chunk.read()
                        output_file.write(chunk_data)
                    
                    os.remove(chunk_file)
                    
                    if progress_callback:
                        progress = ((i + 1) / num_chunks) * 100
                        progress_callback(progress)
            
            return output_path
            
        except Exception as e:
            raise Exception(f"Merge failed: {str(e)}")
    
    def verify_chunks(self, num_chunks):

        missing = []
        for i in range(num_chunks):
            chunk_file = os.path.join(self.chunk_dir, f"chunk_{i}.part")
            if not os.path.exists(chunk_file) or os.path.getsize(chunk_file) == 0:
                missing.append(i)
        return (len(missing) == 0, missing)
    
    def cleanup_chunks(self):
        if os.path.exists(self.chunk_dir):
            for file in os.listdir(self.chunk_dir):
                if file.endswith('.part'):
                    os.remove(os.path.join(self.chunk_dir, file))
    
    def get_chunk_sizes(self, num_chunks):
        sizes = []
        for i in range(num_chunks):
            chunk_file = os.path.join(self.chunk_dir, f"chunk_{i}.part")
            sizes.append(os.path.getsize(chunk_file) if os.path.exists(chunk_file) else 0)
        return sizes


if __name__ == "__main__":
    import tempfile
    test_dir = tempfile.mkdtemp()
    chunk_dir = os.path.join(test_dir, "chunks")
    output_dir = os.path.join(test_dir, "output")
    
    os.makedirs(chunk_dir)
    test_data = [b"Hello ", b"World", b" from ", b"Parallel!"]
    
    for i, data in enumerate(test_data):
        with open(os.path.join(chunk_dir, f"chunk_{i}.part"), 'wb') as f:
            f.write(data)
    
    merger = FileMerger(chunk_dir, output_dir)
    result = merger.merge_chunks(4, "test.txt")
    
    with open(result, 'rb') as f:
        content = f.read()
    
    print(f"Merge test: {'PASSED' if content == b'Hello World from Parallel!' else 'FAILED'}")
    
    import shutil
    shutil.rmtree(test_dir)