/**
 * PixelCanvas — pixel data model for the biopunk drawing interface.
 * Pure data layer, no DOM or rendering dependencies.
 *
 * Grid convention: this._grid[y][x] = colorId | null
 * asColorMap() returns {colorId: [[y, x], ...]} (bioartbot API format).
 */

const MAX_UNDO = 50;

export class PixelCanvas {
  constructor(gridSize = 26) {
    this._size = gridSize;
    this._grid = this._makeGrid(gridSize);
    this._undoStack = [];
    this._redoStack = [];
  }

  // --- Grid helpers ---------------------------------------------------

  _makeGrid(size) {
    const grid = [];
    for (let y = 0; y < size; y++) {
      grid[y] = new Array(size).fill(null);
    }
    return grid;
  }

  _cloneGrid() {
    return this._grid.map(row => row.slice());
  }

  // --- Public getters -------------------------------------------------

  get size() {
    return this._size;
  }

  get pixelCount() {
    let count = 0;
    for (let y = 0; y < this._size; y++) {
      for (let x = 0; x < this._size; x++) {
        if (this._grid[y][x] !== null) count++;
      }
    }
    return count;
  }

  isEmpty() {
    return this.pixelCount === 0;
  }

  // --- Pixel operations -----------------------------------------------

  set(x, y, colorId) {
    if (x < 0 || x >= this._size || y < 0 || y >= this._size) return;
    this._grid[y][x] = colorId;
  }

  unset(x, y) {
    if (x < 0 || x >= this._size || y < 0 || y >= this._size) return;
    this._grid[y][x] = null;
  }

  get(x, y) {
    if (x < 0 || x >= this._size || y < 0 || y >= this._size) return null;
    return this._grid[y][x];
  }

  reset() {
    this._grid = this._makeGrid(this._size);
  }

  fill(colorId) {
    for (let y = 0; y < this._size; y++) {
      for (let x = 0; x < this._size; x++) {
        this._grid[y][x] = colorId;
      }
    }
  }

  // --- Serialization --------------------------------------------------

  /**
   * Returns {colorId: [[y, x], ...]} grouped by color (bioartbot API format).
   */
  asColorMap() {
    const map = {};
    for (let y = 0; y < this._size; y++) {
      for (let x = 0; x < this._size; x++) {
        const c = this._grid[y][x];
        if (c === null) continue;
        if (!map[c]) map[c] = [];
        map[c].push([y, x]);
      }
    }
    return map;
  }

  // --- Resize ---------------------------------------------------------

  resize(newSize) {
    const oldGrid = this._grid;
    const oldSize = this._size;
    this._size = newSize;
    this._grid = this._makeGrid(newSize);
    const limit = Math.min(oldSize, newSize);
    for (let y = 0; y < limit; y++) {
      for (let x = 0; x < limit; x++) {
        this._grid[y][x] = oldGrid[y][x];
      }
    }
    // Clear undo/redo because dimensions changed
    this._undoStack = [];
    this._redoStack = [];
  }

  // --- Undo / Redo ----------------------------------------------------

  pushState() {
    this._undoStack.push(this._cloneGrid());
    if (this._undoStack.length > MAX_UNDO) {
      this._undoStack.shift();
    }
    // New action invalidates redo history
    this._redoStack = [];
  }

  undo() {
    if (!this.canUndo) return;
    this._redoStack.push(this._cloneGrid());
    this._grid = this._undoStack.pop();
  }

  redo() {
    if (!this.canRedo) return;
    this._undoStack.push(this._cloneGrid());
    this._grid = this._redoStack.pop();
  }

  get canUndo() {
    return this._undoStack.length > 0;
  }

  get canRedo() {
    return this._redoStack.length > 0;
  }
}
