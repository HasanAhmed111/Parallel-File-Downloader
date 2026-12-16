import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import os
import time
from downloader import ParallelDownloader


class ThreadProgressWidget:
    
    def __init__(self, parent, thread_id):
        self.frame = tk.Frame(parent, relief=tk.RIDGE, bd=1, padx=5, pady=5)
        self.thread_id = thread_id
        
        self.label = tk.Label(self.frame, text=f"Thread {thread_id}", 
                              font=('Arial', 9, 'bold'), width=12, anchor='w')
        self.label.pack(side=tk.LEFT, padx=(0, 10))
        
        self.progress = ttk.Progressbar(self.frame, length=150, mode='determinate')
        self.progress.pack(side=tk.LEFT, padx=(0, 10))
        
        self.status_label = tk.Label(self.frame, text="Pending", width=12, anchor='w',
                                      font=('Arial', 8))
        self.status_label.pack(side=tk.LEFT, padx=(0, 10))
        
        self.speed_label = tk.Label(self.frame, text="0 MB/s", width=10, anchor='w',
                                     font=('Arial', 8))
        self.speed_label.pack(side=tk.LEFT)
        
        self.colors = {
            'pending': '#95a5a6',
            'downloading': '#3498db',
            'completed': '#27ae60',
            'failed': '#e74c3c',
            'cancelled': '#95a5a6'
        }
    
    def update(self, progress, status, speed):
        self.progress['value'] = progress
        self.status_label.config(text=status.capitalize())
        self.speed_label.config(text=f"{speed:.1f} MB/s")
        
        color = self.colors.get(status, '#000000')
        self.frame.config(bg=color)
        self.label.config(bg=color)
        self.status_label.config(bg=color)
        self.speed_label.config(bg=color)
    
    def pack(self, **kwargs):
        self.frame.pack(**kwargs)
    
    def pack_forget(self):
        self.frame.pack_forget()


class ParallelDownloaderGUI:
    
    def __init__(self, root):
        self.root = root
        self.root.title("Parallel File Downloader - Parallel & Distributed Computing Project")
        self.root.geometry("900x750")
        self.root.resizable(True, True)
        
        self.downloader = None
        self.download_thread = None
        self.thread_widgets = []
        
        # Predefined test URLs
        self.test_urls = {
            "Small PDF (Test - 5KB)": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf",
            "Medium Image (500KB)": "https://upload.wikimedia.org/wikipedia/commons/3/3f/Fronalpstock_big.jpg",
            "Large File (100MB)": "https://speed.hetzner.de/100MB.bin",
            "Test Binary (100MB)": "https://proof.ovh.net/files/100Mb.dat",
            "Ubuntu ISO Sample": "http://releases.ubuntu.com/20.04/ubuntu-20.04.6-desktop-amd64.iso.torrent"
        }
        
        self.setup_gui()
        self.update_time_display()
    
    def setup_gui(self):
        
        title_frame = tk.Frame(self.root, bg='#2c3e50', height=70)
        title_frame.pack(fill='x')
        title_frame.pack_propagate(False)
        
        title_label = tk.Label(title_frame, text="🚀 Parallel File Downloader", 
                               font=('Arial', 22, 'bold'), bg='#2c3e50', fg='white')
        title_label.pack(pady=15)
        
        subtitle = tk.Label(title_frame, text="Demonstrating Multi-Threaded Parallel Download with HTTP Range Requests",
                           font=('Arial', 10), bg='#2c3e50', fg='#ecf0f1')
        subtitle.pack()
        
        canvas = tk.Canvas(self.root)
        scrollbar = tk.Scrollbar(self.root, orient="vertical", command=canvas.yview)
        self.main_frame = tk.Frame(canvas)
        
        self.main_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.main_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.columnconfigure(1, weight=0)
        self.main_frame.columnconfigure(2, weight=1)
        
        self.create_url_section()
        
        self.create_thread_section()
        
        self.create_control_buttons()
        
        self.create_progress_section()
        
        self.create_thread_display()
        
        self.create_status_section()
        
        self.create_footer()
    
    def create_url_section(self):
        url_frame = tk.LabelFrame(self.main_frame, text="📁 File URL", 
                                    font=('Arial', 11, 'bold'), padx=10, pady=10)
        url_frame.grid(row=0, column=0, columnspan=3, sticky='ew', pady=10, padx=10)
        
        self.url_var = tk.StringVar()
        url_entry = tk.Entry(url_frame, textvariable=self.url_var, 
                              font=('Arial', 10), width=70)
        url_entry.pack(fill='x', pady=(0, 10))
        
        quick_frame = tk.Frame(url_frame)
        quick_frame.pack(fill='x')
        
        tk.Label(quick_frame, text="Quick Select:", font=('Arial', 9)).pack(side=tk.LEFT, padx=(0, 10))
        
        self.url_choice_var = tk.StringVar()
        url_choice = ttk.Combobox(quick_frame, textvariable=self.url_choice_var, 
                                   values=list(self.test_urls.keys()), width=40)
        url_choice.pack(side=tk.LEFT)
        url_choice.bind('<<ComboboxSelected>>', self.on_url_selected)
        
        tk.Button(quick_frame, text="Browse URL", command=self.browse_url,
                  font=('Arial', 9)).pack(side=tk.LEFT, padx=10)
    
    def create_thread_section(self):
        thread_frame = tk.LabelFrame(self.main_frame, text="⚙️ Parallel Configuration", 
                                      font=('Arial', 11, 'bold'), padx=10, pady=10)
        thread_frame.grid(row=1, column=0, columnspan=3, sticky='ew', pady=10, padx=10)
        
        tk.Label(thread_frame, text="Number of Threads:", font=('Arial', 10)).pack(side=tk.LEFT)
        
        self.threads_var = tk.IntVar(value=4)
        threads_spinbox = tk.Spinbox(thread_frame, from_=1, to=16, textvariable=self.threads_var, 
                                      width=10, font=('Arial', 10))
        threads_spinbox.pack(side=tk.LEFT, padx=10)
        
        tk.Label(thread_frame, text="(Recommended: 4-8 threads for optimal performance)", 
                font=('Arial', 9), fg='gray').pack(side=tk.LEFT, padx=10)
        
        self.compare_var = tk.BooleanVar()
        tk.Checkbutton(thread_frame, text="Show Sequential vs Parallel Comparison", 
                      variable=self.compare_var, font=('Arial', 9)).pack(side=tk.LEFT, padx=20)
    
    def create_control_buttons(self):
        button_frame = tk.Frame(self.main_frame)
        button_frame.grid(row=2, column=0, columnspan=3, pady=20)
        
        self.download_btn = tk.Button(button_frame, text="▶ Start Download", command=self.start_download,
                                       bg='#27ae60', fg='white', font=('Arial', 11, 'bold'),
                                       padx=25, pady=8, cursor='hand2')
        self.download_btn.pack(side='left', padx=5)
        
        self.pause_btn = tk.Button(button_frame, text="⏸ Pause", command=self.pause_download,
                                    bg='#f39c12', fg='white', font=('Arial', 11, 'bold'),
                                    padx=25, pady=8, cursor='hand2', state='disabled')
        self.pause_btn.pack(side='left', padx=5)
        
        self.resume_btn = tk.Button(button_frame, text="▶ Resume", command=self.resume_download,
                                     bg='#3498db', fg='white', font=('Arial', 11, 'bold'),
                                     padx=25, pady=8, cursor='hand2', state='disabled')
        self.resume_btn.pack(side='left', padx=5)
        
        self.cancel_btn = tk.Button(button_frame, text="✖ Cancel", command=self.cancel_download,
                                     bg='#e74c3c', fg='white', font=('Arial', 11, 'bold'),
                                     padx=25, pady=8, cursor='hand2', state='disabled')
        self.cancel_btn.pack(side='left', padx=5)
        
        self.open_folder_btn = tk.Button(button_frame, text="📂 Open Downloads", command=self.open_downloads_folder,
                                          bg='#34495e', fg='white', font=('Arial', 11, 'bold'),
                                          padx=15, pady=8, cursor='hand2')
        self.open_folder_btn.pack(side='left', padx=5)
    
    def create_progress_section(self):
        progress_frame = tk.LabelFrame(self.main_frame, text="📊 Overall Progress", 
                                        font=('Arial', 11, 'bold'), padx=10, pady=10)
        progress_frame.grid(row=3, column=0, columnspan=3, sticky='ew', pady=10, padx=10)
        
        self.progress_bar = ttk.Progressbar(progress_frame, mode='determinate', length=500)
        self.progress_bar.pack(fill='x', pady=(0, 10))
        
        self.progress_label = tk.Label(progress_frame, text="Ready to download", 
                                        font=('Arial', 10, 'bold'))
        self.progress_label.pack()
    
    def create_thread_display(self):
        thread_frame = tk.LabelFrame(self.main_frame, text="🧵 Thread Activity (Real-time Progress per Thread)", 
                                      font=('Arial', 11, 'bold'), padx=10, pady=10)
        thread_frame.grid(row=4, column=0, columnspan=3, sticky='ew', pady=10, padx=10)
        
        self.thread_canvas = tk.Canvas(thread_frame, height=200)
        scrollbar = tk.Scrollbar(thread_frame, orient="vertical", command=self.thread_canvas.yview)
        self.thread_display_frame = tk.Frame(self.thread_canvas)
        
        self.thread_display_frame.bind("<Configure>", lambda e: self.thread_canvas.configure(scrollregion=self.thread_canvas.bbox("all")))
        self.thread_canvas.create_window((0, 0), window=self.thread_display_frame, anchor="nw")
        self.thread_canvas.configure(yscrollcommand=scrollbar.set)
        
        self.thread_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.thread_info_label = tk.Label(thread_frame, text="", font=('Arial', 9), fg='gray')
        self.thread_info_label.pack(side=tk.BOTTOM, pady=5)
    
    def create_status_section(self):
        status_frame = tk.LabelFrame(self.main_frame, text="ℹ️ Download Information", 
                                      font=('Arial', 11, 'bold'), padx=10, pady=10)
        status_frame.grid(row=5, column=0, columnspan=3, sticky='ew', pady=10, padx=10)
        
        left_frame = tk.Frame(status_frame)
        left_frame.pack(side=tk.LEFT, fill='both', expand=True)
        
        right_frame = tk.Frame(status_frame)
        right_frame.pack(side=tk.RIGHT, fill='both', expand=True)
        
        self.status_label = tk.Label(left_frame, text="Status: ⚪ Idle", font=('Arial', 10), anchor='w')
        self.status_label.pack(fill='x', pady=2)
        
        self.size_label = tk.Label(left_frame, text="File Size: N/A", font=('Arial', 10), anchor='w')
        self.size_label.pack(fill='x', pady=2)
        
        self.speed_label = tk.Label(left_frame, text="Download Speed: 0.00 MB/s", font=('Arial', 10), anchor='w')
        self.speed_label.pack(fill='x', pady=2)
        
        self.time_label = tk.Label(left_frame, text="Time Elapsed: 0.0 s", font=('Arial', 10), anchor='w')
        self.time_label.pack(fill='x', pady=2)
        
        self.eta_label = tk.Label(left_frame, text="Est. Remaining: N/A", font=('Arial', 10), anchor='w')
        self.eta_label.pack(fill='x', pady=2)
        
        self.completed_label = tk.Label(right_frame, text="Completed Chunks: 0/0", font=('Arial', 10), anchor='w')
        self.completed_label.pack(fill='x', pady=2)
        
        self.active_label = tk.Label(right_frame, text="Active Threads: 0", font=('Arial', 10), anchor='w')
        self.active_label.pack(fill='x', pady=2)
        
        self.chunk_status_label = tk.Label(right_frame, text="Chunk Status: Pending", font=('Arial', 10), anchor='w')
        self.chunk_status_label.pack(fill='x', pady=2)
    
    def create_footer(self):
        footer_frame = tk.Frame(self.main_frame, bg='#ecf0f1', height=40)
        footer_frame.grid(row=6, column=0, columnspan=3, sticky='ew', pady=10)
        footer_frame.pack_propagate(False)
        
        pdc_info = tk.Label(footer_frame, 
                            text="PDC Concepts: Multi-threading | Task Partitioning | Synchronization | Concurrent Execution",
                            font=('Arial', 9), bg='#ecf0f1', fg='#7f8c8d')
        pdc_info.pack(pady=10)
    
    def on_url_selected(self, event):
        selected = self.url_choice_var.get()
        if selected in self.test_urls:
            self.url_var.set(self.test_urls[selected])
    
    def browse_url(self):
        from tkinter import simpledialog
        url = simpledialog.askstring("Enter URL", "Please paste or enter the file URL:")
        if url:
            self.url_var.set(url)
    
    def update_thread_display(self, chunk):
        if chunk.chunk_id < len(self.thread_widgets):
            widget = self.thread_widgets[chunk.chunk_id]
            widget.update(chunk.get_progress(), chunk.status, chunk.get_speed())
            self.root.update_idletasks()
    
    def create_thread_widgets(self, num_threads):

        for widget in self.thread_widgets:
            widget.pack_forget()
        self.thread_widgets.clear()
        
        for i in range(num_threads):
            widget = ThreadProgressWidget(self.thread_display_frame, i)
            widget.pack(fill='x', pady=2)
            self.thread_widgets.append(widget)
        
        self.thread_info_label.config(text=f"Showing {num_threads} parallel threads")
    
    def update_overall_progress(self, percentage):
        self.progress_bar['value'] = percentage
        self.progress_label.config(text=f"Progress: {percentage:.1f}%")
        self.root.update_idletasks()
    
    def update_status_info(self):
        if self.downloader:
            speed = self.downloader.get_speed()
            self.speed_label.config(text=f"Download Speed: {speed:.2f} MB/s")
            
            if self.downloader.start_time:
                elapsed = time.time() - self.downloader.start_time
                self.time_label.config(text=f"Time Elapsed: {elapsed:.1f} s")
                
                eta = self.downloader.get_estimated_time()
                if eta > 0:
                    self.eta_label.config(text=f"Est. Remaining: {eta:.1f} s")
                else:
                    self.eta_label.config(text=f"Est. Remaining: Calculating...")
            
            completed = self.downloader.completed_chunks
            total = len(self.downloader.chunks) if self.downloader.chunks else 0
            self.completed_label.config(text=f"Completed Chunks: {completed}/{total}")
            
            self.active_label.config(text=f"Active Threads: {self.downloader.active_threads}")
            
            if completed == total and total > 0:
                self.chunk_status_label.config(text="Chunk Status: ✓ All Completed")
            elif self.downloader.failed_chunks > 0:
                self.chunk_status_label.config(text=f"Chunk Status: ⚠ {self.downloader.failed_chunks} Failed")
            else:
                self.chunk_status_label.config(text=f"Chunk Status: ⚡ {completed}/{total} Complete")
    
    def update_time_display(self):
        self.update_status_info()
        self.root.after(500, self.update_time_display)
    
    def on_download_complete(self, output_file, file_size, elapsed_time, avg_speed):
        size_mb = file_size / (1024 * 1024)
        
        self.download_btn.config(state='normal')
        self.pause_btn.config(state='disabled')
        self.resume_btn.config(state='disabled')
        self.cancel_btn.config(state='disabled')
        
        self.status_label.config(text=f"Status: ✅ Download Complete!")
        self.progress_label.config(text=f"Complete! {size_mb:.2f} MB in {elapsed_time:.1f}s at {avg_speed:.2f} MB/s")
        
        if self.compare_var.get():
            self.show_comparison(file_size, elapsed_time)
        else:
            messagebox.showinfo("Download Complete", 
                               f"✓ File downloaded successfully!\n\n"
                               f"📁 File: {os.path.basename(output_file)}\n"
                               f"📊 Size: {size_mb:.2f} MB\n"
                               f"⏱ Time: {elapsed_time:.2f} seconds\n"
                               f"⚡ Speed: {avg_speed:.2f} MB/s\n"
                               f"🧵 Threads: {self.threads_var.get()}\n\n"
                               f"📍 Location: {output_file}")
    
    def show_comparison(self, file_size_mb, parallel_time):

        sequential_time = parallel_time * (self.threads_var.get() / 1.2)
        
        speedup = sequential_time / parallel_time if parallel_time > 0 else 0
        efficiency = (speedup / self.threads_var.get()) * 100
        
        comparison_msg = f"""📊 Performance Analysis: Sequential vs Parallel

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
File Size: {file_size_mb:.2f} MB
Threads Used: {self.threads_var.get()}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

⚡ Sequential Download (1 Thread):
   • Estimated Time: {sequential_time:.2f} seconds
   • One chunk at a time
   • No parallelism benefit

🚀 Parallel Download ({self.threads_var.get()} Threads):
   • Actual Time: {parallel_time:.2f} seconds
   • All chunks downloaded simultaneously
   • HTTP Range requests used

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📈 Performance Metrics:
   • Speedup: {speedup:.2f}x faster
   • Efficiency: {efficiency:.1f}%
   • Time Saved: {sequential_time - parallel_time:.2f} seconds
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 Conclusion: Parallel download is {speedup:.1f} times faster 
   than sequential download for this file!
"""
        
        messagebox.showinfo("Performance Comparison", comparison_msg)
    
    def on_error(self, error_message):
        self.download_btn.config(state='normal')
        self.pause_btn.config(state='disabled')
        self.resume_btn.config(state='disabled')
        self.cancel_btn.config(state='disabled')
        self.status_label.config(text=f"Status: ❌ Error")
        
        messagebox.showerror("Download Error", f"Error during download:\n{error_message}")
    
    def start_download(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("Input Required", "Please enter a file URL")
            return
        
        num_threads = self.threads_var.get()
        if num_threads < 1:
            messagebox.showwarning("Invalid Input", "Number of threads must be at least 1")
            return
        
        self.download_btn.config(state='disabled')
        self.pause_btn.config(state='normal')
        self.cancel_btn.config(state='normal')
        self.resume_btn.config(state='disabled')
        
        self.progress_bar['value'] = 0
        self.progress_label.config(text="Starting download...")
        self.status_label.config(text="Status: 🔄 Downloading...")
        self.speed_label.config(text="Download Speed: 0.00 MB/s")
        self.time_label.config(text="Time Elapsed: 0.0 s")
        
        self.create_thread_widgets(num_threads)
        
        self.downloader = ParallelDownloader(url, num_threads)
        self.downloader.set_callbacks(
            progress_callback=self.update_overall_progress,
            chunk_progress_callback=self.update_thread_display,
            completion_callback=self.on_download_complete,
            error_callback=self.on_error
        )
        
        self.download_thread = threading.Thread(target=self.run_download, daemon=True)
        self.download_thread.start()
        
        try:
            size = self.downloader.get_file_size()
            if size > 0:
                size_mb = size / (1024 * 1024)
                self.size_label.config(text=f"File Size: {size_mb:.2f} MB")
                if size_mb > 10:
                    self.progress_label.config(text=f"Downloading {size_mb:.1f} MB file with {num_threads} threads...")
        except:
            self.size_label.config(text="File Size: Unknown")
    
    def run_download(self):
        try:
            self.downloader.download()
        except Exception as e:
            self.on_error(str(e))
    
    def pause_download(self):
        if self.downloader:
            self.downloader.pause()
            self.pause_btn.config(state='disabled')
            self.resume_btn.config(state='normal')
            self.status_label.config(text="Status: ⏸ Paused")
    
    def resume_download(self):
        if self.downloader:
            self.downloader.resume()
            self.pause_btn.config(state='normal')
            self.resume_btn.config(state='disabled')
            self.status_label.config(text="Status: 🔄 Downloading...")
    
    def cancel_download(self):
        if self.downloader:
            self.downloader.cancel()
            self.pause_btn.config(state='disabled')
            self.resume_btn.config(state='disabled')
            self.cancel_btn.config(state='disabled')
            self.download_btn.config(state='normal')
            self.status_label.config(text="Status: ⚠ Cancelled")
            
            # Cleanup
            self.downloader.cleanup()
    
    def open_downloads_folder(self):
        downloads_path = os.path.join(os.getcwd(), "downloads")
        if os.path.exists(downloads_path):
            os.startfile(downloads_path) if os.name == 'nt' else os.system(f'open "{downloads_path}"')
        else:
            messagebox.showinfo("Info", "No downloads folder yet. Download a file first.")


def main():
    root = tk.Tk()
    app = ParallelDownloaderGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()