class Node:
    def __init__(self, data):
        self.data = data
        self.next = None


class LinkedList:
    def __init__(self):
        self.head = None
        self.tail = None

    def append(self, data):
        node = Node(data)
        if self.head is None:
            self.head = node
        else:
            self.tail.next = node
        self.tail = node

    def search(self, value, key="id"):
        current = self.head
        while current:
            if current.data[key] == value:
                return current.data
            current = current.next
        return None

    def update(self, value, data, key="id"):
        current = self.head
        while current:
            if current.data[key] == value:
                current.data = data
                return True
            current = current.next
        return False

    def delete(self, value, key="id"):
        current = self.head
        previous = None
        while current:
            if current.data[key] == value:
                if previous is None:
                    self.head = current.next
                else:
                    previous.next = current.next
                if current == self.tail:
                    self.tail = previous
                return current.data
            previous = current
            current = current.next
        return None

    def to_list(self):
        values = []
        current = self.head
        while current:
            values.append(current.data)
            current = current.next
        return values
