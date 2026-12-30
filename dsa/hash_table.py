class HashTable:
    def __init__(self, size=10):
        self.buckets = [[] for i in range(size)]

    def hash(self, key):
        return sum(ord(c) for c in str(key)) % len(self.buckets)

    def insert(self, key, value):
        bucket = self.buckets[self.hash(key)]
        for i in range(len(bucket)):
            if bucket[i][0] == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))

    def search(self, key):
        for stored_key, value in self.buckets[self.hash(key)]:
            if stored_key == key:
                return value
        return None
