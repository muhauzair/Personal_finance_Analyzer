from .queue import Queue
from .stack import Stack


class Graph:
    def __init__(self):
        self.adjacency = {}

    def add_vertex(self, vertex):
        if vertex not in self.adjacency:
            self.adjacency[vertex] = []

    def add_edge(self, a, b):
        self.add_vertex(a)
        self.add_vertex(b)
        if a != b and b not in self.adjacency[a]:
            self.adjacency[a].append(b)
            self.adjacency[b].append(a)

    def bfs(self, start):
        if start not in self.adjacency:
            return []
        queue = Queue()
        queue.enqueue(start)
        visited = {start}
        result = []
        while not queue.is_empty():
            current = queue.dequeue()
            result.append(current)
            for neighbor in self.adjacency[current]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.enqueue(neighbor)
        return result

    def dfs(self, start):
        if start not in self.adjacency:
            return []
        stack = Stack()
        stack.push(start)
        visited = set()
        result = []
        while not stack.is_empty():
            current = stack.pop()
            if current not in visited:
                visited.add(current)
                result.append(current)
                for neighbor in reversed(self.adjacency[current]):
                    if neighbor not in visited:
                        stack.push(neighbor)
        return result
