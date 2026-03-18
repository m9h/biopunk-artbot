/**
 * BiopunkSTLViewer — Three.js STL viewer with biopunk aesthetic.
 * ES module using Three.js from CDN.
 */

import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.162.0/build/three.module.js';
import { OrbitControls } from 'https://cdn.jsdelivr.net/npm/three@0.162.0/examples/jsm/controls/OrbitControls.js';
import { STLLoader } from 'https://cdn.jsdelivr.net/npm/three@0.162.0/examples/jsm/loaders/STLLoader.js';

const DEFAULTS = {
  bgColor: 0x0a0a0a,
  wireColor: 0x00ff41,
  solidColor: 0x00cc33,
  specularColor: 0x00ff41,
  ambientColor: 0x004400,
  directionalColor: 0x00ff41,
  directionalIntensity: 0.8,
  gridSize: 200,
  gridDivisions: 20,
  gridColor: 0x1a1a1a,
  gridCenterColor: 0x222222,
  axesSize: 20,
  fov: 45,
  minDistance: 10,
  maxDistance: 500,
  dampingFactor: 0.05,
};

export class BiopunkSTLViewer {
  /**
   * @param {string} containerId  DOM id of the container element
   * @param {object} options      Optional overrides (reserved for future use)
   */
  constructor(containerId, options = {}) {
    this.container = document.getElementById(containerId);
    if (!this.container) {
      throw new Error(`BiopunkSTLViewer: container #${containerId} not found`);
    }
    this.options = { ...DEFAULTS, ...options };
    this.mesh = null;
    this.wireframeEnabled = true;
    this.modelInfo = null;
    this._animationId = null;

    this._initRenderer();
    this._initScene();
    this._initCamera();
    this._initControls();
    this._initGrid();
    this._initAxes();
    this._initLights();
    this._initOverlays();
    this._initResizeObserver();
    this._animate();
  }

  /* ------------------------------------------------------------------ */
  /*  Initialisation helpers                                            */
  /* ------------------------------------------------------------------ */

  _initRenderer() {
    const { clientWidth: w, clientHeight: h } = this.container;
    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: false,
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(w, h);
    this.renderer.setClearColor(this.options.bgColor);
    this.renderer.domElement.style.display = 'block';
    this.container.appendChild(this.renderer.domElement);
  }

  _initScene() {
    this.scene = new THREE.Scene();
  }

  _initCamera() {
    const { clientWidth: w, clientHeight: h } = this.container;
    this.camera = new THREE.PerspectiveCamera(
      this.options.fov,
      w / h,
      0.1,
      2000
    );
    // Default position: looking at a ~200 mm build plate from upper front-right
    this.camera.position.set(150, 120, 200);
    this.camera.lookAt(0, 0, 0);
    this._defaultCameraPos = this.camera.position.clone();
    this._defaultCameraTarget = new THREE.Vector3(0, 0, 0);
  }

  _initControls() {
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = this.options.dampingFactor;
    this.controls.minDistance = this.options.minDistance;
    this.controls.maxDistance = this.options.maxDistance;
    this.controls.target.set(0, 0, 0);
  }

  _initGrid() {
    this.grid = new THREE.GridHelper(
      this.options.gridSize,
      this.options.gridDivisions,
      this.options.gridCenterColor,
      this.options.gridColor
    );
    this.grid.position.y = 0;
    this.scene.add(this.grid);
  }

  _initAxes() {
    this.axes = new THREE.AxesHelper(this.options.axesSize);
    this.scene.add(this.axes);
  }

  _initLights() {
    // Ambient — always present but dim for wireframe, visible for solid
    this.ambientLight = new THREE.AmbientLight(this.options.ambientColor, 1);
    this.scene.add(this.ambientLight);

    // Directional from upper-right
    this.directionalLight = new THREE.DirectionalLight(
      this.options.directionalColor,
      this.options.directionalIntensity
    );
    this.directionalLight.position.set(100, 150, 100);
    this.scene.add(this.directionalLight);
  }

  _initOverlays() {
    // Model info overlay (top-right of container)
    this._infoOverlay = document.createElement('div');
    this._infoOverlay.className = 'stl-info-overlay';
    this._infoOverlay.style.display = 'none';
    this.container.appendChild(this._infoOverlay);

    // Loading overlay
    this._loadingOverlay = document.createElement('div');
    this._loadingOverlay.className = 'stl-loading-overlay';
    this._loadingOverlay.textContent = 'LOADING STL...';
    this._loadingOverlay.style.display = 'none';
    this.container.appendChild(this._loadingOverlay);
  }

  _initResizeObserver() {
    this._resizeObserver = new ResizeObserver(() => {
      this._handleResize();
    });
    this._resizeObserver.observe(this.container);
  }

  _handleResize() {
    const { clientWidth: w, clientHeight: h } = this.container;
    if (w === 0 || h === 0) return;
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
  }

  /* ------------------------------------------------------------------ */
  /*  Animation loop                                                     */
  /* ------------------------------------------------------------------ */

  _animate() {
    this._animationId = requestAnimationFrame(() => this._animate());
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }

  /* ------------------------------------------------------------------ */
  /*  Public API                                                         */
  /* ------------------------------------------------------------------ */

  /**
   * Load an STL from a File object (from file input or drag-drop).
   * @param {File} file
   * @returns {Promise<object>}  Model info {width, height, depth, triangles}
   */
  loadFile(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = (e) => {
        try {
          this.loadArrayBuffer(e.target.result);
          resolve(this.getModelInfo());
        } catch (err) {
          reject(err);
        }
      };
      reader.onerror = () => reject(new Error('Failed to read file'));
      this._showLoading(true);
      reader.readAsArrayBuffer(file);
    });
  }

  /**
   * Load an STL from an ArrayBuffer.
   * @param {ArrayBuffer} buffer
   */
  loadArrayBuffer(buffer) {
    this._showLoading(true);

    // Remove previous mesh
    if (this.mesh) {
      this.scene.remove(this.mesh);
      this.mesh.geometry.dispose();
      if (this.mesh.material) this.mesh.material.dispose();
      this.mesh = null;
    }

    const loader = new STLLoader();
    const geometry = loader.parse(buffer);

    // Center geometry at origin
    geometry.computeBoundingBox();
    const box = geometry.boundingBox;
    const center = new THREE.Vector3();
    box.getCenter(center);
    geometry.translate(-center.x, -center.y, -center.z);

    // Recompute after centering
    geometry.computeBoundingBox();
    const bb = geometry.boundingBox;
    const size = new THREE.Vector3();
    bb.getSize(size);

    // Store model info
    const triangles = geometry.attributes.position.count / 3;
    this.modelInfo = {
      width: parseFloat(size.x.toFixed(2)),
      height: parseFloat(size.y.toFixed(2)),
      depth: parseFloat(size.z.toFixed(2)),
      triangles: triangles,
    };

    // Lift model so bottom sits on build plate (y=0)
    const yOffset = -bb.min.y;

    // Create material based on current wireframe state
    const material = this.wireframeEnabled
      ? this._makeWireframeMaterial()
      : this._makeSolidMaterial();

    this.mesh = new THREE.Mesh(geometry, material);
    this.mesh.position.y = yOffset;
    this.scene.add(this.mesh);

    // Camera: frame the model
    this.zoomToFit();
    this._updateInfoOverlay();
    this._showLoading(false);
  }

  /**
   * Enable or disable wireframe rendering.
   * @param {boolean} enabled
   */
  setWireframe(enabled) {
    this.wireframeEnabled = enabled;
    if (!this.mesh) return;
    this.mesh.material.dispose();
    this.mesh.material = enabled
      ? this._makeWireframeMaterial()
      : this._makeSolidMaterial();
  }

  /**
   * Toggle wireframe on/off and return the new state.
   * @returns {boolean}  New wireframe state
   */
  toggleWireframe() {
    this.setWireframe(!this.wireframeEnabled);
    return this.wireframeEnabled;
  }

  /**
   * Change the model material color.
   * @param {string} hexColor  e.g. "#ff0000"
   */
  setColor(hexColor) {
    if (!this.mesh) return;
    this.mesh.material.color.set(hexColor);
  }

  /**
   * Reset camera to the default orbit position.
   */
  resetCamera() {
    this.camera.position.copy(this._defaultCameraPos);
    this.controls.target.copy(this._defaultCameraTarget);
    this.controls.update();
  }

  /**
   * Auto-fit the loaded model within the camera view.
   */
  zoomToFit() {
    if (!this.mesh) return;

    const geometry = this.mesh.geometry;
    geometry.computeBoundingBox();
    const box = geometry.boundingBox.clone();

    // Account for mesh position offset (model lifted onto plate)
    const worldBox = box.clone();
    worldBox.min.add(this.mesh.position);
    worldBox.max.add(this.mesh.position);

    const size = new THREE.Vector3();
    worldBox.getSize(size);
    const center = new THREE.Vector3();
    worldBox.getCenter(center);

    const maxDim = Math.max(size.x, size.y, size.z);
    const fov = this.camera.fov * (Math.PI / 180);
    let cameraDistance = (maxDim / 2) / Math.tan(fov / 2);
    cameraDistance *= 1.6; // padding

    this.camera.position.set(
      center.x + cameraDistance * 0.6,
      center.y + cameraDistance * 0.5,
      center.z + cameraDistance * 0.7
    );
    this.controls.target.copy(center);
    this.controls.update();

    // Update defaults so resetCamera uses this framing
    this._defaultCameraPos = this.camera.position.clone();
    this._defaultCameraTarget = center.clone();
  }

  /**
   * Return model dimensions and triangle count.
   * @returns {object|null}  {width, height, depth, triangles} in mm, or null
   */
  getModelInfo() {
    return this.modelInfo;
  }

  /**
   * Dispose all Three.js resources and remove the canvas.
   */
  dispose() {
    if (this._animationId) {
      cancelAnimationFrame(this._animationId);
      this._animationId = null;
    }
    if (this._resizeObserver) {
      this._resizeObserver.disconnect();
      this._resizeObserver = null;
    }
    if (this.mesh) {
      this.mesh.geometry.dispose();
      this.mesh.material.dispose();
    }
    if (this.controls) {
      this.controls.dispose();
    }
    if (this.renderer) {
      this.renderer.dispose();
      if (this.renderer.domElement.parentElement) {
        this.renderer.domElement.parentElement.removeChild(this.renderer.domElement);
      }
    }
    // Remove overlays
    if (this._infoOverlay && this._infoOverlay.parentElement) {
      this._infoOverlay.parentElement.removeChild(this._infoOverlay);
    }
    if (this._loadingOverlay && this._loadingOverlay.parentElement) {
      this._loadingOverlay.parentElement.removeChild(this._loadingOverlay);
    }
    this.scene = null;
    this.camera = null;
    this.renderer = null;
    this.controls = null;
    this.mesh = null;
  }

  /* ------------------------------------------------------------------ */
  /*  Private helpers                                                    */
  /* ------------------------------------------------------------------ */

  _makeWireframeMaterial() {
    return new THREE.MeshBasicMaterial({
      wireframe: true,
      color: this.options.wireColor,
    });
  }

  _makeSolidMaterial() {
    return new THREE.MeshPhongMaterial({
      color: this.options.solidColor,
      specular: this.options.specularColor,
      shininess: 30,
      wireframe: false,
    });
  }

  _showLoading(show) {
    if (this._loadingOverlay) {
      this._loadingOverlay.style.display = show ? 'flex' : 'none';
    }
  }

  _updateInfoOverlay() {
    if (!this._infoOverlay || !this.modelInfo) return;
    const m = this.modelInfo;
    this._infoOverlay.textContent =
      `${m.width} x ${m.height} x ${m.depth} mm | ${m.triangles.toLocaleString()} triangles`;
    this._infoOverlay.style.display = 'block';
  }
}
