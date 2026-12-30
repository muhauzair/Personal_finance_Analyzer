from .linked_list import Node


class Queue:
    def __init__(self):
        self.front = None
        self.rear = None
        self.count = 0

    def enqueue(self, data):
        node = Node(data)
        if self.rear is None:
            self.front = node
        else:
            self.rear.next = node
        self.rear = node
        self.count += 1

    def dequeue(self):
        if self.is_empty():
            return None
        data = self.front.data
        self.front = self.front.next
        if self.front is None:
            self.rear = None
        self.count -= 1
        return data

    def peek(self):
        return None if self.is_empty() else self.front.data

    def is_empty(self):
        return self.front is None

    def size(self):
        return self.count

    def to_list(self):
        result = []
        current = self.front
        while current:
            result.append(current.data)
            current = current.next
        return result
