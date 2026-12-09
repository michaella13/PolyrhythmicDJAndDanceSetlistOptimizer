#!/usr/bin/env python3
"""
Priority Queue Benchmark: HW07 Doubly-Linked List vs Python heapq
CSE 20312 Final Project - Bootstrap Subproject
"""

import os                        # build the save path for the chart
import time                      # perf_counter() for precise timing
import random                    # random priorities for test data
import heapq                     # binary min-heap being compared against
import matplotlib
matplotlib.use('Agg')            # draw to a file, no window; must come before pyplot import
import matplotlib.pyplot as plt


class Node:
    """Doubly-linked list node for HW07 priority queue implementation."""
    def __init__(self, priority, item):
        self.priority = priority   # sort key (lower = higher priority)
        self.item = item           # stored data
        self.prev = None           # link to previous node
        self.next = None           # link to next node


class LinkedListPriorityQueueHW07:
    """
    HW07 Priority Queue implementation using a sorted doubly-linked list.
    Every push performs a linear search (O(N)) to insert the item in sorted order.
    """
    def __init__(self):
        # Dummy head/tail hold no data; they remove front/back edge cases
        self.head = Node(None, None)
        self.tail = Node(None, None)
        self.head.next = self.tail       # empty list: head <-> tail
        self.tail.prev = self.head
        self.size = 0
        self.comparisons = 0             # priority checks made during pushes

    def push(self, priority, item):
        new_node = Node(priority, item)
        curr = self.head.next            # start at first real node

        # Walk until a larger priority is found (or the end): O(N)
        while curr != self.tail:
            self.comparisons += 1
            if curr.priority > priority:
                break
            curr = curr.next

        # Splice new_node in before curr (order matters: step 3 uses curr.prev)
        new_node.prev = curr.prev        # 1. new -> previous node
        new_node.next = curr             # 2. new -> curr
        curr.prev.next = new_node        # 3. previous node -> new
        curr.prev = new_node             # 4. curr -> new
        self.size += 1

    def pop(self):
        if self.size == 0:
            raise IndexError("pop from empty priority queue")
        # List is sorted, so the smallest is right after head: O(1)
        first = self.head.next
        self.head.next = first.next      # head skips over first
        first.next.prev = self.head      # next node points back to head
        self.size -= 1
        return first.priority, first.item


def run_benchmark():
    sizes = [100, 1000, 5000, 10000]     # N values to test
    hw07_times = []
    heapq_times = []
    hw07_comps = []

    print("=" * 65)
    print(" PRIORITY QUEUE BENCHMARK: HW07 Linked-List vs Python heapq")
    print("=" * 65)
    print(f"{'N':<8} | {'HW07 Time (ms)':<16} | {'heapq Time (ms)':<16} | {'HW07 Comparisons':<18}")
    print("-" * 65)

    random.seed(42)  # same "random" numbers every run, so results are reproducible

    for N in sizes:
        # Build test data before timing; both queues get the same items
        items = [(random.uniform(0, 100), f"Track_{i}") for i in range(N)]

        # --- HW07 Linked List: time N pushes ---
        ll_pq = LinkedListPriorityQueueHW07()
        start = time.perf_counter()
        for prio, item in items:
            ll_pq.push(prio, item)
        end = time.perf_counter()
        hw07_time_ms = (end - start) * 1000   # seconds -> milliseconds
        hw07_times.append(hw07_time_ms)
        hw07_comps.append(ll_pq.comparisons)

        # --- heapq: time N pushes ---
        heap = []
        start = time.perf_counter()
        for prio, item in items:
            heapq.heappush(heap, (prio, item))
        end = time.perf_counter()
        heapq_time_ms = (end - start) * 1000
        heapq_times.append(heapq_time_ms)

        # :, adds thousands separators to the comparison count
        print(f"{N:<8} | {hw07_time_ms:<16.2f} | {heapq_time_ms:<16.2f} | {ll_pq.comparisons:<18,}")

    print("=" * 65)

    # Plot: red circles = HW07, blue squares = heapq
    plt.figure(figsize=(9, 5))
    plt.plot(sizes, hw07_times, 'ro-', label='HW07 Linked-List PQ ($O(N^2)$ Build)')
    plt.plot(sizes, heapq_times, 'bs-', label='Python heapq Binary Min-Heap ($O(N \\log N)$ Build)')
    plt.title('Priority Queue Insertion Performance: HW07 vs. heapq', fontsize=12, fontweight='bold')
    plt.xlabel('Number of Items ($N$)', fontsize=11)
    plt.ylabel('Execution Time (milliseconds)', fontsize=11)
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend(fontsize=10)
    plt.tight_layout()

    # Save the chart next to this script (works on any computer)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(script_dir, 'benchmark_hw07_vs_heapq.png')
    plt.savefig(out_path, dpi=200)
    plt.close()
    print(f"Chart saved to {out_path}")


if __name__ == '__main__':
    run_benchmark()