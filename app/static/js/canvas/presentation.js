/**
 * DrawingController — mediator between PixelCanvas model, p5 sketch, and DOM.
 * Handles mode, color selection, brush, undo/redo, API communication.
 */

const DEMO_COLORS = [
  { id: 1, name: 'amilCP (blue)',    rgba: [0, 0, 255, 255] },
  { id: 2, name: 'amilGFP (green)',  rgba: [0, 255, 0, 255] },
  { id: 3, name: 'mRFP1 (red)',      rgba: [255, 0, 0, 255] },
  { id: 4, name: 'cjBlue',           rgba: [0, 100, 255, 255] },
  { id: 5, name: 'eforRed',          rgba: [200, 0, 50, 255] },
  { id: 6, name: 'fwYellow',         rgba: [255, 200, 0, 255] },
];

const DEMO_LOCATIONS = [
  { name: 'Counter Culture Labs', id: 1 },
  { name: 'Genspace', id: 2 },
];

export class DrawingController {
  constructor(model, sketchApi) {
    this._model = model;
    this._sketch = sketchApi;
    this._mode = 'draw';
    this._selectedColorId = null;
    this._selectedColorRGBA = null;
    this._colors = [];
    this._locations = [];
    this._colorMap = {};   // id -> {name, rgba}
  }

  // --- Mode -----------------------------------------------------------

  setDrawMode() {
    this._mode = 'draw';
    this._sketch.setMode('draw');
  }

  setEraseMode() {
    this._mode = 'erase';
    this._sketch.setMode('erase');
  }

  get mode() {
    return this._mode;
  }

  // --- Color ----------------------------------------------------------

  selectColor(colorId, rgba) {
    this._selectedColorId = colorId;
    this._selectedColorRGBA = rgba;
    this._sketch.setSelectedColor(colorId, rgba);
  }

  get selectedColor() {
    return {
      id: this._selectedColorId,
      rgba: this._selectedColorRGBA,
    };
  }

  get colors() {
    return this._colors;
  }

  get colorMap() {
    return this._colorMap;
  }

  // --- Brush ----------------------------------------------------------

  setBrushSize(size) {
    this._sketch.setBrushSize(size);
  }

  // --- Actions --------------------------------------------------------

  fillAll() {
    if (this._selectedColorId === null) return;
    this._model.pushState();
    this._model.fill(this._selectedColorId);
    this._sketch.redraw();
  }

  clearAll() {
    this._model.pushState();
    this._model.reset();
    this._sketch.redraw();
  }

  undo() {
    this._model.undo();
    this._sketch.redraw();
  }

  redo() {
    this._model.redo();
    this._sketch.redraw();
  }

  // --- API loading ----------------------------------------------------

  async loadColors(apiUrl = '/api/colors') {
    try {
      const resp = await fetch(apiUrl);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      // Expect data.colors or data.data or data itself as array
      const colors = data.colors || data.data || data;
      if (Array.isArray(colors) && colors.length > 0) {
        this._colors = colors;
      } else {
        throw new Error('Empty color list');
      }
    } catch (err) {
      console.warn('Could not load colors from API, using demo palette:', err.message);
      this._colors = DEMO_COLORS;
    }
    this._buildColorMap();
    this._registerColorLookup();
    return this._colors;
  }

  async loadLocations(apiUrl = '/api/locations') {
    try {
      const resp = await fetch(apiUrl);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      const locations = data.locations || data.data || data;
      if (Array.isArray(locations) && locations.length > 0) {
        this._locations = locations;
      } else {
        throw new Error('Empty location list');
      }
    } catch (err) {
      console.warn('Could not load locations from API, using demo list:', err.message);
      this._locations = DEMO_LOCATIONS;
    }
    return this._locations;
  }

  _buildColorMap() {
    this._colorMap = {};
    for (const c of this._colors) {
      this._colorMap[c.id] = { name: c.name, rgba: c.rgba };
    }
  }

  _registerColorLookup() {
    const lookup = {};
    for (const c of this._colors) {
      lookup[c.id] = c.rgba;
    }
    this._sketch.registerColorLookup(lookup);
  }

  // --- Submission -----------------------------------------------------

  validateForm(title, email) {
    const errors = [];
    // Title: 1-50 chars, alphanumeric + spaces
    if (!title || title.trim().length === 0) {
      errors.push('Title is required.');
    } else if (title.length > 50) {
      errors.push('Title must be 50 characters or fewer.');
    } else if (!/^[\w\s]+$/.test(title)) {
      errors.push('Title may only contain letters, numbers, and spaces.');
    }
    // Email: must contain @
    if (!email || !email.includes('@')) {
      errors.push('A valid email address is required.');
    }
    // Canvas not empty
    if (this._model.isEmpty()) {
      errors.push('Draw something before submitting.');
    }
    return {
      valid: errors.length === 0,
      errors,
    };
  }

  async submit(title, email, location) {
    const payload = {
      title,
      email,
      art: this._model.asColorMap(),
      canvas_size: { x: this._model.size, y: this._model.size },
    };
    if (location) {
      payload.location = location;
    }

    try {
      const resp = await fetch('/api/artpieces', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await resp.json();
      if (!resp.ok) {
        const msg = (data.errors && data.errors.length > 0)
          ? data.errors.map(e => e.message || e.code || e).join(', ')
          : 'Submission failed.';
        return { success: false, message: msg };
      }
      return { success: true, data };
    } catch (err) {
      return { success: false, message: err.message || 'Network error.' };
    }
  }
}
