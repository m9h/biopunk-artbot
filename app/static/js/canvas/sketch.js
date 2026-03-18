/**
 * p5.js drawing sketch for the biopunk pixel canvas.
 * Uses instance mode so we can mount multiple sketches on one page.
 *
 * createDrawingSketch(containerId, model, options) => p5 instance
 */

export function createDrawingSketch(containerId, model, options = {}) {
  const {
    onPixelChanged = () => {},
    onDraw = () => {},
    cellSize = 18,
  } = options;

  let gridSize = model.size;
  let totalPx = gridSize * cellSize;

  // Interaction state
  let mode = 'draw';            // 'draw' | 'erase'
  let brushSize = 1;            // 1, 3, 5
  let selectedColorRGBA = null; // [r, g, b, a]
  let selectedColorId = null;

  // View transform
  let zoom = 1.0;
  let panX = 0;
  let panY = 0;
  let isPanning = false;
  let panStartX = 0;
  let panStartY = 0;
  let panStartPanX = 0;
  let panStartPanY = 0;

  // Drawing state
  let isDrawing = false;
  let lastCellX = -1;
  let lastCellY = -1;

  // Expose setters for external control
  const api = {
    setMode(m) { mode = m; },
    getMode() { return mode; },
    setBrushSize(s) { brushSize = s; },
    getBrushSize() { return brushSize; },
    setSelectedColor(id, rgba) {
      selectedColorId = id;
      selectedColorRGBA = rgba;
    },
    getSelectedColorId() { return selectedColorId; },
    getSelectedColorRGBA() { return selectedColorRGBA; },
    // Allow external resize
    resizeGrid(newModel) {
      gridSize = newModel.size;
      totalPx = gridSize * cellSize;
      zoom = 1.0;
      panX = 0;
      panY = 0;
      if (p5inst) {
        const canvasW = Math.min(totalPx + 80, 700);
        const canvasH = Math.min(totalPx + 80, 700);
        p5inst.resizeCanvas(canvasW, canvasH);
      }
    },
    getP5() { return p5inst; },
  };

  let p5inst = null;

  const sketch = (p) => {
    p.setup = () => {
      const canvasW = Math.min(totalPx + 80, 700);
      const canvasH = Math.min(totalPx + 80, 700);
      const cnv = p.createCanvas(canvasW, canvasH);
      cnv.parent(containerId);
      p.noLoop();          // We redraw on demand
      p.pixelDensity(1);
      p.textFont('Courier New');
    };

    p.draw = () => {
      p.background(10);  // #0a0a0a

      p.push();
      // Center the grid in the canvas
      const offsetX = (p.width - totalPx * zoom) / 2 + panX;
      const offsetY = (p.height - totalPx * zoom) / 2 + panY;
      p.translate(offsetX, offsetY);
      p.scale(zoom);

      // --- Plate circle (petri dish outline) ---
      p.noFill();
      p.stroke(0, 80, 30, 100);  // dim green
      p.strokeWeight(2 / zoom);
      const plateRadius = totalPx / 2;
      p.ellipse(totalPx / 2, totalPx / 2, totalPx + 8, totalPx + 8);

      // --- Grid cells ---
      p.strokeWeight(0.5 / zoom);
      for (let gy = 0; gy < gridSize; gy++) {
        for (let gx = 0; gx < gridSize; gx++) {
          const px = gx * cellSize;
          const py = gy * cellSize;
          const colorId = model.get(gx, gy);
          if (colorId !== null) {
            // Look up color via callback
            const rgba = getColorRGBA(colorId);
            if (rgba) {
              p.fill(rgba[0], rgba[1], rgba[2], rgba[3]);
            } else {
              p.fill(0, 255, 65);
            }
          } else {
            p.fill(17);  // #111
          }
          p.stroke(26, 26, 26);  // #1a1a1a grid lines
          p.rect(px, py, cellSize, cellSize);
        }
      }

      // --- Brush hover preview ---
      if (p.mouseX >= 0 && p.mouseX < p.width && p.mouseY >= 0 && p.mouseY < p.height) {
        const cell = screenToCell(p.mouseX, p.mouseY, offsetX, offsetY);
        if (cell) {
          const half = Math.floor(brushSize / 2);
          for (let dy = -half; dy <= half; dy++) {
            for (let dx = -half; dx <= half; dx++) {
              const cx = cell.x + dx;
              const cy = cell.y + dy;
              if (cx >= 0 && cx < gridSize && cy >= 0 && cy < gridSize) {
                const px = cx * cellSize;
                const py = cy * cellSize;
                if (mode === 'draw' && selectedColorRGBA) {
                  p.fill(selectedColorRGBA[0], selectedColorRGBA[1], selectedColorRGBA[2], 80);
                } else if (mode === 'erase') {
                  p.fill(255, 0, 0, 40);
                } else {
                  p.fill(255, 255, 255, 30);
                }
                p.noStroke();
                p.rect(px, py, cellSize, cellSize);
              }
            }
          }
        }
      }

      p.pop();

      onDraw(p);
    };

    // --- Coordinate transform ---

    function screenToCell(sx, sy, ox, oy) {
      if (ox === undefined) {
        ox = (p.width - totalPx * zoom) / 2 + panX;
        oy = (p.height - totalPx * zoom) / 2 + panY;
      }
      const gx = Math.floor((sx - ox) / (cellSize * zoom));
      const gy = Math.floor((sy - oy) / (cellSize * zoom));
      if (gx < 0 || gx >= gridSize || gy < 0 || gy >= gridSize) return null;
      return { x: gx, y: gy };
    }

    // --- Paint / erase with brush ---

    function applyBrush(cell) {
      if (!cell) return;
      const half = Math.floor(brushSize / 2);
      for (let dy = -half; dy <= half; dy++) {
        for (let dx = -half; dx <= half; dx++) {
          const cx = cell.x + dx;
          const cy = cell.y + dy;
          if (cx >= 0 && cx < gridSize && cy >= 0 && cy < gridSize) {
            if (mode === 'draw' && selectedColorId !== null) {
              model.set(cx, cy, selectedColorId);
              onPixelChanged(cx, cy, selectedColorId);
            } else if (mode === 'erase') {
              model.unset(cx, cy);
              onPixelChanged(cx, cy, null);
            }
          }
        }
      }
    }

    // --- Mouse events ---

    p.mousePressed = (e) => {
      // Only handle clicks on our canvas
      if (e.target !== p.canvas) return;

      // Middle mouse or Alt+left for panning
      if (e.button === 1 || (e.button === 0 && e.altKey)) {
        isPanning = true;
        panStartX = p.mouseX;
        panStartY = p.mouseY;
        panStartPanX = panX;
        panStartPanY = panY;
        return;
      }

      if (e.button === 0) {
        // Save state for undo before starting a stroke
        model.pushState();
        isDrawing = true;
        const cell = screenToCell(p.mouseX, p.mouseY);
        if (cell) {
          lastCellX = cell.x;
          lastCellY = cell.y;
          applyBrush(cell);
          p.redraw();
        }
      }
    };

    p.mouseDragged = (e) => {
      if (isPanning) {
        panX = panStartPanX + (p.mouseX - panStartX);
        panY = panStartPanY + (p.mouseY - panStartY);
        p.redraw();
        return;
      }

      if (isDrawing) {
        const cell = screenToCell(p.mouseX, p.mouseY);
        if (cell && (cell.x !== lastCellX || cell.y !== lastCellY)) {
          lastCellX = cell.x;
          lastCellY = cell.y;
          applyBrush(cell);
          p.redraw();
        }
      }
    };

    p.mouseReleased = () => {
      isDrawing = false;
      isPanning = false;
      lastCellX = -1;
      lastCellY = -1;
    };

    p.mouseMoved = () => {
      // Redraw for hover preview
      p.redraw();
    };

    // --- Mouse wheel zoom ---

    p.mouseWheel = (e) => {
      if (e.target !== p.canvas) return;
      e.preventDefault();

      const zoomFactor = 0.1;
      const oldZoom = zoom;

      if (e.delta < 0) {
        zoom = Math.min(3.0, zoom + zoomFactor);
      } else {
        zoom = Math.max(0.5, zoom - zoomFactor);
      }

      // Zoom centered on cursor
      const offsetX = (p.width - totalPx * oldZoom) / 2 + panX;
      const offsetY = (p.height - totalPx * oldZoom) / 2 + panY;
      const newOffsetX = (p.width - totalPx * zoom) / 2 + panX;
      const newOffsetY = (p.height - totalPx * zoom) / 2 + panY;

      // Adjust pan to keep point under cursor stationary
      const worldX = (p.mouseX - offsetX) / oldZoom;
      const worldY = (p.mouseY - offsetY) / oldZoom;
      panX += p.mouseX - (newOffsetX + worldX * zoom);
      panY += p.mouseY - (newOffsetY + worldY * zoom);

      p.redraw();
      return false;
    };
  };

  // Color lookup: external code registers a resolver via api
  let colorLookup = {};
  api.registerColorLookup = (lookup) => { colorLookup = lookup; };

  function getColorRGBA(colorId) {
    if (colorLookup[colorId]) return colorLookup[colorId];
    return null;
  }

  // Create the p5 instance
  p5inst = new p5(sketch);
  api.getP5 = () => p5inst;
  api.redraw = () => { if (p5inst) p5inst.redraw(); };

  return api;
}
