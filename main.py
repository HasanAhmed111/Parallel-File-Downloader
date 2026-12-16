import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui import main

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 PARALLEL FILE DOWNLOADER")
    print("=" * 60)
    print("\n📚 Parallel & Distributed Computing Concepts Demonstrated:")
    print("   • Multi-threading (Multiple threads download simultaneously)")
    print("   • Task Partitioning (File divided into chunks)")
    print("   • Synchronization (Thread locks and condition variables)")
    print("   • Concurrent Execution (All threads run in parallel)")
    print("   • Shared Resource Handling (Protected counters)")
    print("\n💡 HTTP Range Requests used for chunk downloading")
    print("📊 Real-time progress for each thread displayed")
    print("\nStarting GUI...\n")
    
    main()