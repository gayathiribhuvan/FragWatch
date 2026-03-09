"""
Memory Allocator DSA Engine
Implements: First Fit, Best Fit, Worst Fit, Next Fit
Data Structures: Doubly Linked List of Memory Blocks
"""

from dataclasses import dataclass, field
from typing import Optional, List, Tuple
import time
import random


@dataclass
class MemoryBlock:
    start: int
    size: int
    is_free: bool = True
    process_id: Optional[str] = None
    process_name: Optional[str] = None
    color: Optional[str] = None
    allocated_at: float = field(default_factory=time.time)

    @property
    def end(self):
        return self.start + self.size

    def __repr__(self):
        status = f"FREE" if self.is_free else f"{self.process_name}({self.process_id})"
        return f"[{self.start}-{self.end} | {self.size}KB | {status}]"


class MemoryAllocator:
    """
    Simulates OS memory management using a doubly linked list of blocks.
    Supports First Fit, Best Fit, Worst Fit, Next Fit strategies.
    Tracks fragmentation, utilization, and operation history.
    """

    PROCESS_COLORS = [
        "#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7",
        "#DDA0DD", "#98D8C8", "#F7DC6F", "#BB8FCE", "#85C1E9",
        "#F0B27A", "#82E0AA", "#F1948A", "#AED6F1", "#A9DFBF",
    ]

    def __init__(self, total_memory: int = 1024):
        self.total_memory = total_memory
        self.blocks: List[MemoryBlock] = [MemoryBlock(start=0, size=total_memory)]
        self.next_fit_pointer = 0
        self.history: List[dict] = []
        self.process_counter = 0
        self.color_index = 0
        self.stats = {
            "total_allocations": 0,
            "total_deallocations": 0,
            "failed_allocations": 0,
            "compactions": 0,
        }

    def _next_color(self):
        color = self.PROCESS_COLORS[self.color_index % len(self.PROCESS_COLORS)]
        self.color_index += 1
        return color

    def _get_free_memory(self):
        return sum(b.size for b in self.blocks if b.is_free)

    def _get_used_memory(self):
        return sum(b.size for b in self.blocks if not b.is_free)

    def _external_fragmentation(self):
        """Largest free block / total free memory — closer to 0 = more fragmented"""
        free_blocks = [b.size for b in self.blocks if b.is_free]
        if not free_blocks or sum(free_blocks) == 0:
            return 0.0
        return (1 - max(free_blocks) / sum(free_blocks)) * 100

    def _split_block(self, block: MemoryBlock, size: int, process_id: str, process_name: str, color: str):
        """Split a free block into allocated + remaining free"""
        idx = self.blocks.index(block)
        remaining = block.size - size

        # Allocate the block
        block.size = size
        block.is_free = False
        block.process_id = process_id
        block.process_name = process_name
        block.color = color
        block.allocated_at = time.time()

        # Add remaining free block if space left
        if remaining > 0:
            new_free = MemoryBlock(start=block.start + size, size=remaining)
            self.blocks.insert(idx + 1, new_free)

    def allocate(self, size: int, process_name: str, strategy: str = "first_fit") -> Tuple[bool, str]:
        """
        Allocate memory using the specified strategy.
        Returns (success, message)
        """
        self.process_counter += 1
        process_id = f"P{self.process_counter}"
        color = self._next_color()

        free_blocks = [(i, b) for i, b in enumerate(self.blocks) if b.is_free and b.size >= size]

        if not free_blocks:
            self.stats["failed_allocations"] += 1
            self.process_counter -= 1  # rollback counter
            msg = f"❌ FAILED: No block large enough for {process_name} ({size}KB). Free: {self._get_free_memory()}KB"
            self._log(strategy, "ALLOCATE_FAIL", process_name, size, msg)
            return False, msg

        target_block = None

        if strategy == "first_fit":
            # First block that fits
            _, target_block = free_blocks[0]

        elif strategy == "best_fit":
            # Smallest block that fits (minimizes waste)
            _, target_block = min(free_blocks, key=lambda x: x[1].size)

        elif strategy == "worst_fit":
            # Largest block (maximizes leftover space)
            _, target_block = max(free_blocks, key=lambda x: x[1].size)

        elif strategy == "next_fit":
            # Like first fit but starts from last allocation point
            # Search from next_fit_pointer onwards (wrapping around)
            all_free = [(i, b) for i, b in enumerate(self.blocks) if b.is_free and b.size >= size]
            after = [(i, b) for i, b in all_free if i >= self.next_fit_pointer]
            candidates = after if after else all_free
            if candidates:
                idx, target_block = candidates[0]
                self.next_fit_pointer = idx + 1
            else:
                self.stats["failed_allocations"] += 1
                return False, f"❌ FAILED: Next Fit found no suitable block for {process_name}"

        if target_block:
            self._split_block(target_block, size, process_id, process_name, color)
            self.stats["total_allocations"] += 1
            msg = f"✅ Allocated {size}KB to {process_name} ({process_id}) at address {target_block.start}"
            self._log(strategy, "ALLOCATE", process_name, size, msg, process_id)
            return True, msg

        return False, "❌ Allocation failed unexpectedly."

    def deallocate(self, process_id: str) -> Tuple[bool, str]:
        """Free memory held by a process and merge adjacent free blocks"""
        target = None
        for block in self.blocks:
            if not block.is_free and block.process_id == process_id:
                target = block
                break

        if not target:
            return False, f"❌ Process {process_id} not found."

        process_name = target.process_name
        freed_size = target.size
        target.is_free = True
        target.process_id = None
        target.process_name = None
        target.color = None

        self._merge_free_blocks()
        self.stats["total_deallocations"] += 1
        msg = f"🗑️ Freed {freed_size}KB from {process_name} ({process_id})"
        self._log("", "DEALLOCATE", process_name, freed_size, msg, process_id)
        return True, msg

    def _merge_free_blocks(self):
        """Coalesce adjacent free blocks"""
        merged = True
        while merged:
            merged = False
            for i in range(len(self.blocks) - 1):
                if self.blocks[i].is_free and self.blocks[i + 1].is_free:
                    self.blocks[i].size += self.blocks[i + 1].size
                    self.blocks.pop(i + 1)
                    merged = True
                    break

    def compact(self) -> str:
        """Compact memory - move all processes to start, merge all free space at end"""
        allocated = [b for b in self.blocks if not b.is_free]
        total_free = sum(b.size for b in self.blocks if b.is_free)
        total_used = sum(b.size for b in allocated)

        # Rebuild blocks list: all allocated first, then one big free block
        new_blocks = []
        cursor = 0
        for block in allocated:
            new_block = MemoryBlock(
                start=cursor, size=block.size, is_free=False,
                process_id=block.process_id, process_name=block.process_name,
                color=block.color, allocated_at=block.allocated_at
            )
            new_blocks.append(new_block)
            cursor += block.size

        if total_free > 0:
            new_blocks.append(MemoryBlock(start=cursor, size=total_free))

        self.blocks = new_blocks
        self.next_fit_pointer = 0
        self.stats["compactions"] += 1
        return f"✅ Compacted! Moved {len(allocated)} processes. {total_free}KB consolidated at end."

    def reset(self):
        """Reset to initial state"""
        self.__init__(self.total_memory)

    def get_allocated_processes(self) -> List[MemoryBlock]:
        return [b for b in self.blocks if not b.is_free]

    def get_snapshot(self) -> dict:
        """Full state snapshot for display"""
        return {
            "blocks": list(self.blocks),
            "total_memory": self.total_memory,
            "free_memory": self._get_free_memory(),
            "used_memory": self._get_used_memory(),
            "utilization": round(self._get_used_memory() / self.total_memory * 100, 1),
            "fragmentation": round(self._external_fragmentation(), 1),
            "num_free_blocks": sum(1 for b in self.blocks if b.is_free),
            "num_allocated": sum(1 for b in self.blocks if not b.is_free),
            "stats": dict(self.stats),
        }

    def _log(self, strategy, op_type, process_name, size, message, process_id=None):
        self.history.append({
            "timestamp": time.strftime("%H:%M:%S"),
            "strategy": strategy,
            "operation": op_type,
            "process": process_name,
            "process_id": process_id,
            "size": size,
            "message": message,
            "free_after": self._get_free_memory(),
            "frag_after": round(self._external_fragmentation(), 1),
        })

    def simulate_scenario(self, scenario: str, strategy: str):
        """Pre-built scenarios to demo different behaviors"""
        self.reset()

        if scenario == "fragmentation_demo":
            # Allocate many small blocks then free alternates to show fragmentation
            processes = [("App A", 100), ("App B", 80), ("App C", 120),
                         ("App D", 60), ("App E", 90), ("App F", 70)]
            for name, size in processes:
                self.allocate(size, name, strategy)
            # Free alternates
            for pid in ["P1", "P3", "P5"]:
                self.deallocate(pid)

        elif scenario == "best_vs_worst":
            # Show how strategy affects leftover holes
            for name, size in [("Browser", 200), ("Editor", 150), ("Terminal", 80)]:
                self.allocate(size, name, strategy)

        elif scenario == "compaction_needed":
            # Create heavy fragmentation then show compaction fixes it
            for name, size in [("P1", 100), ("P2", 100), ("P3", 100),
                                ("P4", 100), ("P5", 100), ("P6", 100),
                                ("P7", 100), ("P8", 100)]:
                self.allocate(size, name, strategy)
            for pid in ["P1", "P3", "P5", "P7"]:
                self.deallocate(pid)

        elif scenario == "oom_stress":
            # Fill memory to near-full then try to over-allocate
            for name, size in [("Chrome", 300), ("VSCode", 250), ("Slack", 200)]:
                self.allocate(size, name, strategy)
            self.allocate(400, "Python Script", strategy)  # This should fail
