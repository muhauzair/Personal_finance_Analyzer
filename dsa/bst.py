class TreeNode:
    def __init__(self, value):
        self.value = value
        self.left = None
        self.right = None


class BST:
    def __init__(self):
        self.root = None

    def insert(self, value):
        self.root = self._insert(self.root, value)

    def _insert(self, node, value):
        if node is None:
            return TreeNode(value)
        if value < node.value:
            node.left = self._insert(node.left, value)
        elif value > node.value:
            node.right = self._insert(node.right, value)
        return node

    def search(self, value):
        current = self.root
        while current:
            if current.value == value:
                return True
            if value < current.value:
                current = current.left
            else:
                current = current.right
        return False

    def traverse(self, order="inorder"):
        result = []
        def visit(node):
            if node is None:
                return
            if order == "preorder":
                result.append(node.value)
            visit(node.left)
            if order == "inorder":
                result.append(node.value)
            visit(node.right)
            if order == "postorder":
                result.append(node.value)
        visit(self.root)
        return result
