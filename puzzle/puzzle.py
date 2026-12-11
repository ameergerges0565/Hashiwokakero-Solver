
from graph import graph_utils as gx

from .island import Island
from .bridge import Bridge


class Puzzle:

    def __init__(self, rows, cols):

        if not isinstance(rows, int) or isinstance(rows, bool) or rows <= 0:
            raise ValueError("Rows must be a positive integer")

        if not isinstance(cols, int) or isinstance(cols, bool) or cols <= 0:
            raise ValueError("Columns must be a positive integer")

        self.rows = rows
        self.cols = cols

        self.grid = [
            [None for _ in range(cols)]
            for _ in range(rows)
        ]

        self.islands = []
        self.bridges = []

    @classmethod
    def from_string(cls, text):

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Puzzle input cannot be empty")

        lines = [line.strip() for line in text.strip().splitlines()]

        rows = len(lines)
        cols = max(len(line) for line in lines)

        puzzle = cls(rows, cols)

        island_id = 0

        for row, line in enumerate(lines):
            for col, char in enumerate(line):

                if char.isdigit():
                    puzzle.add_island(
                        island_id,
                        row,
                        col,
                        int(char)
                    )
                    island_id += 1

                elif char != "." and not char.isspace():
                    raise ValueError(f"Invalid character: {char}")

        return puzzle

    def add_island(self, island_id, row, col, required_bridges):

        if not isinstance(row, int) or isinstance(row, bool):
            raise ValueError("Row must be an integer")

        if not isinstance(col, int) or isinstance(col, bool):
            raise ValueError("Column must be an integer")

        if not isinstance(required_bridges, int) or isinstance(required_bridges, bool):
            raise ValueError("Required bridges must be an integer")

        if required_bridges < 0:
            raise ValueError("Required bridges cannot be negative")

        if row < 0 or row >= self.rows or col < 0 or col >= self.cols:
            raise ValueError("Island position is outside the grid")

        if self.grid[row][col] is not None:
            raise ValueError("This position is already occupied")

        if self.get_island_by_id(island_id) is not None:
            raise ValueError("Island ID already exists")

        island = Island(island_id, row, col, required_bridges)
        self.islands.append(island)
        self.grid[row][col] = island

        return island

    def get_island_by_id(self, island_id):

        for island in self.islands:
            if island.id == island_id:
                return island

        return None

    def is_island_between(self, island1, island2):

        if island1.row == island2.row:

            row = island1.row
            start = min(island1.col, island2.col)
            end = max(island1.col, island2.col)

            for col in range(start + 1, end):
                if self.grid[row][col] is not None:
                    return True

        elif island1.col == island2.col:

            col = island1.col
            start = min(island1.row, island2.row)
            end = max(island1.row, island2.row)

            for row in range(start + 1, end):
                if self.grid[row][col] is not None:
                    return True

        return False

    def find_possible_connections(self):

        connections = []

        for i in range(len(self.islands)):
            for j in range(i + 1, len(self.islands)):

                island1 = self.islands[i]
                island2 = self.islands[j]

                same_row = island1.row == island2.row
                same_col = island1.col == island2.col

                if (same_row or same_col) and not self.is_island_between(island1, island2):
                    connections.append((island1.id, island2.id))

        return connections

    def get_island_neighbors(self, island_id):

        island = self.get_island_by_id(island_id)

        if island is None:
            return []

        neighbors = []

        for other in self.islands:

            if other.id == island_id:
                continue

            same_row = island.row == other.row
            same_col = island.col == other.col

            if (same_row or same_col) and not self.is_island_between(island, other):
                neighbors.append(other)

        return neighbors

    def get_bridge_between(self, island1_id, island2_id):

        for bridge in self.bridges:

            ids = (bridge.island1.id, bridge.island2.id)

            if ids == (island1_id, island2_id) or ids == (island2_id, island1_id):
                return bridge

        return None

    def would_cross(self, island1_id, island2_id):
        """Check whether a new bridge would cross any existing bridge."""
        islands = gx.island_map(self)
        new_edge = (island1_id, island2_id)
        for bridge in self.bridges:
            existing_edge = (bridge.island1.id, bridge.island2.id)
            if gx.edge_crosses(self, new_edge, existing_edge, islands):
                return True
        return False

    def is_solved(self):
        """True when all clues are met, no bridges cross and one network remains."""
        if not self.islands:
            return True
        connections = self.find_possible_connections()
        chromosome = []
        for island1_id, island2_id in connections:
            bridge = self.get_bridge_between(island1_id, island2_id)
            chromosome.append(bridge.count if bridge else 0)
        return gx.evaluate(self, connections, chromosome).valid

    def add_bridge(self, island1_id, island2_id, count=1):

        island1 = self.get_island_by_id(island1_id)
        island2 = self.get_island_by_id(island2_id)

        if island1 is None or island2 is None:
            raise ValueError("One or both islands do not exist")

        if island1_id == island2_id:
            raise ValueError("Cannot connect an island to itself")

        if not isinstance(count, int) or isinstance(count, bool) or count not in (1, 2):
            raise ValueError("Bridge count must be 1 or 2")

        same_row = island1.row == island2.row
        same_col = island1.col == island2.col

        if not (same_row or same_col):
            raise ValueError("Islands must be in the same row or column")

        if self.is_island_between(island1, island2):
            raise ValueError("There is another island between them")

        bridge = self.get_bridge_between(island1_id, island2_id)
        current_count = bridge.count if bridge else 0

        if current_count + count > 2:
            raise ValueError("Maximum two bridges are allowed")

        if island1.current_bridges + count > island1.required_bridges:
            raise ValueError(f"Island {island1.id} has reached its bridge limit")

        if island2.current_bridges + count > island2.required_bridges:
            raise ValueError(f"Island {island2.id} has reached its bridge limit")

        if self.would_cross(island1_id, island2_id):
            raise ValueError("Bridge would cross an existing bridge")

        if bridge is None:
            bridge = Bridge(island1, island2, count)
            self.bridges.append(bridge)
        else:
            bridge.count += count

        island1.current_bridges += count
        island2.current_bridges += count

    def remove_bridge(self, island1_id, island2_id, count=1):

        if not isinstance(count, int) or isinstance(count, bool) or count not in (1, 2):
            raise ValueError("Bridge count to remove must be 1 or 2")

        bridge = self.get_bridge_between(island1_id, island2_id)

        if bridge is None:
            raise ValueError("No bridge exists between these islands")

        if bridge.count < count:
            raise ValueError("Cannot remove more bridges than currently exist")

        bridge.count -= count
        bridge.island1.current_bridges -= count
        bridge.island2.current_bridges -= count

        if bridge.count == 0:
            self.bridges.remove(bridge)

    def check_bridge_requirements(self):

        for island in self.islands:
            if island.current_bridges != island.required_bridges:
                return False

        return True

    def get_remaining_bridges(self, island_id):

        island = self.get_island_by_id(island_id)

        if island is None:
            return None

        return island.required_bridges - island.current_bridges

    def get_island_degree(self, island_id):

        island = self.get_island_by_id(island_id)

        if island is None:
            return 0

        degree = 0

        for bridge in self.bridges:
            if bridge.island1.id == island_id or bridge.island2.id == island_id:
                degree += 1

        return degree

    def reset_puzzle(self):

        self.bridges.clear()

        for island in self.islands:
            island.current_bridges = 0

        self.grid = [
            [None for _ in range(self.cols)]
            for _ in range(self.rows)
        ]

        for island in self.islands:
            self.grid[island.row][island.col] = island

    def print_grid(self):

        for row in self.grid:
            for cell in row:
                if cell is None:
                    print(".", end=" ")
                else:
                    print(cell.required_bridges, end=" ")
            print()

    def print_islands(self):

        for island in self.islands:
            print(
                f"Island {island.id}: "
                f"Position=({island.row}, {island.col}), "
                f"Required={island.required_bridges}, "
                f"Current={island.current_bridges}"
            )

    def print_bridges(self):

        if not self.bridges:
            print("No bridges have been added.")
            return

        for bridge in self.bridges:
            print(
                f"Bridge: Island {bridge.island1.id} "
                f"<--> Island {bridge.island2.id}, "
                f"Count={bridge.count}"
            )
