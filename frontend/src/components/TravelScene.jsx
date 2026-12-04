import { useEffect, useRef } from "react";
import * as THREE from "three";

const DESTINATION_NAMES = ["Dharamshala", "Manali", "Rishikesh"];

function makeRidge({ peaks, zStart, zEnd, low, high, heightScale, segmentsX = 118, segmentsZ = 26 }) {
  const positions = [];
  const colors = [];
  const indices = [];
  const lowColor = new THREE.Color(low);
  const highColor = new THREE.Color(high);
  const snowColor = new THREE.Color("#c5f5f4");
  const ridgeHeight = (x) => peaks.reduce((sum, [center, width, height]) => {
    const distance = (x - center) / width;
    return sum + height * Math.exp(-(distance * distance));
  }, 0.05);

  for (let zi = 0; zi <= segmentsZ; zi += 1) {
    const depth = zi / segmentsZ;
    for (let xi = 0; xi <= segmentsX; xi += 1) {
      const u = xi / segmentsX;
      const x = THREE.MathUtils.lerp(-7, 7, u);
      const z = THREE.MathUtils.lerp(zStart, zEnd, depth);
      const shoulder = Math.pow(Math.max(0, Math.sin(Math.PI * u)), 0.3);
      const rib = Math.sin(x * 4.4 + depth * 7.3) * 0.035 + Math.cos(x * 8.2 - depth * 5.8) * 0.018;
      const folded = Math.sin(x * 2.1 + depth * 2.8) * 0.09 * depth;
      const y = Math.max(0.035, (ridgeHeight(x) * THREE.MathUtils.lerp(0.54, 1, depth) + rib + folded) * heightScale * shoulder);
      positions.push(x, y, z);
      const altitude = THREE.MathUtils.clamp((y - 0.3) / (2.8 * heightScale), 0, 1);
      const tint = lowColor.clone().lerp(highColor, Math.pow(altitude, 0.72));
      if (altitude > 0.69) tint.lerp(snowColor, (altitude - 0.69) * 2.5);
      colors.push(tint.r, tint.g, tint.b);
    }
  }
  for (let zi = 0; zi < segmentsZ; zi += 1) {
    for (let xi = 0; xi < segmentsX; xi += 1) {
      const a = zi * (segmentsX + 1) + xi;
      const b = a + segmentsX + 1;
      indices.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}

function createCloud(scene, x, y, z, scale, material) {
  const cloud = new THREE.Group();
  [[-.48, 0, .39], [-.18, .13, .55], [.17, .07, .49], [.48, -.01, .36], [0, -.12, .42]].forEach(([px, py, radius]) => {
    const puff = new THREE.Mesh(new THREE.SphereGeometry(radius, 14, 10), material);
    puff.position.set(px, py, 0);
    puff.scale.y = 0.48;
    cloud.add(puff);
  });
  cloud.position.set(x, y, z);
  cloud.scale.setScalar(scale);
  scene.add(cloud);
  return cloud;
}

function buildWaypoint(scene, point, index, markers) {
  const group = new THREE.Group();
  const stem = new THREE.Mesh(
    new THREE.CylinderGeometry(0.012, 0.045, 0.48, 8, 1, true),
    new THREE.MeshBasicMaterial({ color: "#47e8ff", transparent: true, opacity: 0.34, depthWrite: false }),
  );
  stem.position.y = 0.25;
  group.add(stem);
  const marker = new THREE.Mesh(
    new THREE.IcosahedronGeometry(0.105, 2),
    new THREE.MeshStandardMaterial({ color: "#c7fbff", emissive: "#21cce8", emissiveIntensity: 1.8, roughness: 0.25, metalness: 0.12 }),
  );
  marker.position.y = 0.53;
  marker.userData.waypointIndex = index;
  group.add(marker);
  const ring = new THREE.Mesh(
    new THREE.TorusGeometry(0.21, 0.012, 6, 48),
    new THREE.MeshBasicMaterial({ color: index === 1 ? "#6deaff" : "#8d81ff", transparent: true, opacity: 0.9 }),
  );
  ring.rotation.x = -Math.PI / 2;
  ring.position.y = 0.035;
  group.add(ring);
  group.position.copy(point);
  scene.add(group);
  markers.push({ group, marker, ring, stem, index });
}

export default function TravelScene({ selectedIndex = 1, onSelect, paused = false }) {
  const containerRef = useRef(null);
  const pausedRef = useRef(paused);
  const controlRef = useRef(null);
  const selectedIndexRef = useRef(selectedIndex);
  const onSelectRef = useRef(onSelect);
  useEffect(() => { selectedIndexRef.current = selectedIndex; }, [selectedIndex]);
  useEffect(() => { onSelectRef.current = onSelect; }, [onSelect]);
  useEffect(() => {
    pausedRef.current = paused;
    if (paused) controlRef.current?.pause();
    else controlRef.current?.resume();
  }, [paused]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return undefined;
    let renderer;
    let animationFrame = 0;
    let resizeObserver;
    let visibilityObserver;
    let active = true;
    let visible = true;
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const smallScreen = window.matchMedia("(max-width: 700px)").matches;
    const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
    const scroll = { value: 0, target: 0 };
    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#070c1b");
    scene.fog = new THREE.FogExp2("#121d37", 0.033);
    const camera = new THREE.PerspectiveCamera(39, 1, 0.1, 70);
    camera.position.set(0, 3.7, 9.6);
    camera.lookAt(0, 1.12, -1.9);

    try {
      renderer = new THREE.WebGLRenderer({ alpha: false, antialias: !smallScreen, powerPreference: "high-performance" });
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.25;
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, smallScreen ? 1.1 : 1.55));
      renderer.setSize(container.clientWidth, container.clientHeight, false);
      renderer.domElement.className = "travel-scene-canvas";
      renderer.domElement.setAttribute("aria-hidden", "true");
      renderer.domElement.setAttribute("role", "presentation");
      container.appendChild(renderer.domElement);
    } catch {
      return undefined;
    }

    scene.add(new THREE.HemisphereLight("#bdcaff", "#1c203b", 1.8));
    const keyLight = new THREE.DirectionalLight("#e8e8ff", 2.8);
    keyLight.position.set(-4, 8, 5);
    scene.add(keyLight);
    const cyanRim = new THREE.DirectionalLight("#32dfff", 2.3);
    cyanRim.position.set(5, 4, -2);
    scene.add(cyanRim);
    const violetFill = new THREE.PointLight("#784dff", 12, 15, 2);
    violetFill.position.set(-3, 1.2, 1.5);
    scene.add(violetFill);

    const far = new THREE.Mesh(
      makeRidge({ peaks: [[-5.2, .84, 2.1], [-3.7, .64, 3.0], [-2.15, .74, 2.1], [-.3, .82, 3.1], [1.8, .76, 2.7], [3.8, .8, 3.25], [5.4, .66, 2.15]], zStart: -6.3, zEnd: -4.7, low: "#282a54", high: "#8890c1", heightScale: 1.2, segmentsX: smallScreen ? 78 : 118, segmentsZ: smallScreen ? 18 : 26 }),
      new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .94, metalness: .02, flatShading: true }),
    );
    scene.add(far);
    const middle = new THREE.Mesh(
      makeRidge({ peaks: [[-5.2, 1.2, 1.25], [-3.3, 1.03, 1.8], [-1.1, .88, 1.35], [1.2, 1.04, 2.0], [3.3, .96, 1.48], [5.1, .86, 1.8]], zStart: -4.2, zEnd: -2.1, low: "#202b61", high: "#4c7798", heightScale: 1, segmentsX: smallScreen ? 78 : 118, segmentsZ: smallScreen ? 18 : 26 }),
      new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .96, flatShading: true }),
    );
    scene.add(middle);
    const foreground = new THREE.Mesh(
      makeRidge({ peaks: [[-5.2, 1.55, .8], [-3.1, 1.28, 1.05], [-.7, 1.3, .83], [1.7, 1.45, 1.12], [4.1, 1.4, .88]], zStart: -1.9, zEnd: 1.7, low: "#101d43", high: "#324f79", heightScale: .76, segmentsX: smallScreen ? 78 : 118, segmentsZ: smallScreen ? 18 : 26 }),
      new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, flatShading: true }),
    );
    scene.add(foreground);

    const atmosphere = new THREE.Mesh(
      new THREE.SphereGeometry(0.9, 32, 24),
      new THREE.MeshBasicMaterial({ color: "#8b64ff", transparent: true, opacity: .68 }),
    );
    atmosphere.position.set(3.35, 3.5, -6.2);
    scene.add(atmosphere);
    const atmosphereGlow = new THREE.Sprite(new THREE.SpriteMaterial({ color: "#5649ff", transparent: true, opacity: .22, depthWrite: false }));
    atmosphereGlow.position.copy(atmosphere.position);
    atmosphereGlow.scale.set(4.4, 4.4, 1);
    scene.add(atmosphereGlow);

    const cloudMaterial = new THREE.MeshBasicMaterial({ color: "#a9c3ff", transparent: true, opacity: .22, depthWrite: false });
    const clouds = [
      createCloud(scene, -4.3, 3.6, -3.8, 1.05, cloudMaterial),
      createCloud(scene, -.55, 4.35, -5.15, .7, cloudMaterial),
      createCloud(scene, 4.3, 3.0, -3.4, .88, cloudMaterial),
    ];

    const starsCount = smallScreen ? 90 : 220;
    const starPositions = new Float32Array(starsCount * 3);
    for (let index = 0; index < starsCount; index += 1) {
      starPositions[index * 3] = (Math.random() - .5) * 19;
      starPositions[index * 3 + 1] = 2.7 + Math.random() * 6.2;
      starPositions[index * 3 + 2] = -7.6 + Math.random() * 2;
    }
    const starGeometry = new THREE.BufferGeometry();
    starGeometry.setAttribute("position", new THREE.BufferAttribute(starPositions, 3));
    const stars = new THREE.Points(starGeometry, new THREE.PointsMaterial({ color: "#b9c9ff", size: .024, transparent: true, opacity: .62, sizeAttenuation: true }));
    scene.add(stars);

    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-5.1, .56, -1.48), new THREE.Vector3(-4.1, .7, -1.62),
      new THREE.Vector3(-3.1, .91, -1.68), new THREE.Vector3(-2.15, .74, -1.77),
      new THREE.Vector3(-1.05, .71, -1.84), new THREE.Vector3(.1, .96, -1.82),
      new THREE.Vector3(1.15, .81, -1.73), new THREE.Vector3(2.25, .66, -1.6),
      new THREE.Vector3(3.35, .82, -1.43), new THREE.Vector3(4.55, .64, -1.2),
    ]);
    const routeAura = new THREE.Mesh(new THREE.TubeGeometry(curve, 150, .078, 7, false), new THREE.MeshBasicMaterial({ color: "#6158ff", transparent: true, opacity: .36, depthWrite: false }));
    const routeCore = new THREE.Mesh(new THREE.TubeGeometry(curve, 150, .018, 6, false), new THREE.MeshBasicMaterial({ color: "#5de9ff", transparent: true, opacity: .96 }));
    routeAura.position.y += .08;
    routeCore.position.y += .08;
    scene.add(routeAura, routeCore);
    const traveler = new THREE.Mesh(new THREE.IcosahedronGeometry(.072, 2), new THREE.MeshBasicMaterial({ color: "#f4ffff" }));
    const travelerGlow = new THREE.PointLight("#48e6ff", 3.2, 1.5, 2);
    scene.add(traveler, travelerGlow);

    const markers = [];
    [0.12, 0.53, 0.92].forEach((progress, index) => buildWaypoint(scene, curve.getPointAt(progress), index, markers));
    const markerMeshes = markers.map(({ marker }) => marker);
    const raycaster = new THREE.Raycaster();
    const pointerNdc = new THREE.Vector2();

    const updatePointer = (event) => {
      if (smallScreen || reducedMotion) return;
      const rect = container.getBoundingClientRect();
      pointer.tx = ((event.clientX - rect.left) / rect.width - .5) * .36;
      pointer.ty = ((event.clientY - rect.top) / rect.height - .5) * -.2;
      pointerNdc.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
      pointerNdc.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointerNdc, camera);
      const hit = raycaster.intersectObjects(markerMeshes, false)[0];
      renderer.domElement.style.cursor = hit ? "pointer" : "grab";
    };
    const selectMarker = (event) => {
      const rect = container.getBoundingClientRect();
      pointerNdc.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
      pointerNdc.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointerNdc, camera);
      const hit = raycaster.intersectObjects(markerMeshes, false)[0];
      if (!hit) return;
      const index = hit.object.userData.waypointIndex;
      selectedIndexRef.current = index;
      markers.forEach(({ marker, ring, index: markerIndex }) => {
        const selected = markerIndex === index;
        marker.material.emissiveIntensity = selected ? 2.4 : 1.1;
        ring.material.opacity = selected ? .96 : .5;
      });
      if (reducedMotion || pausedRef.current) renderer.render(scene, camera);
      onSelectRef.current?.(index, DESTINATION_NAMES[index]);
    };
    const resetPointer = () => {
      pointer.tx = 0;
      pointer.ty = 0;
      renderer.domElement.style.cursor = "grab";
    };
    const updateScroll = () => { scroll.target = THREE.MathUtils.clamp(window.scrollY / 700, 0, 1); };
    container.addEventListener("pointermove", updatePointer, { passive: true });
    container.addEventListener("click", selectMarker);
    container.addEventListener("pointerleave", resetPointer);
    window.addEventListener("scroll", updateScroll, { passive: true });
    updateScroll();

    const resize = () => {
      if (!renderer || !container.clientWidth || !container.clientHeight) return;
      camera.aspect = container.clientWidth / container.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(container.clientWidth, container.clientHeight, false);
      renderer.render(scene, camera);
    };
    if ("ResizeObserver" in window) {
      resizeObserver = new ResizeObserver(resize);
      resizeObserver.observe(container);
    } else window.addEventListener("resize", resize);

    const render = (time = 0) => {
      if (!active || !renderer) return;
      const seconds = time * .001;
      if (!reducedMotion) {
        clouds.forEach((cloud, index) => {
          cloud.position.x += Math.sin(seconds * .12 + index * 2.4) * .00045;
          cloud.position.y += Math.sin(seconds * .22 + index) * .00016;
        });
        const progress = (seconds * .035) % 1;
        const movingPoint = curve.getPointAt(progress);
        traveler.position.copy(movingPoint);
        traveler.position.y += .12 + Math.sin(seconds * 2.2) * .025;
        travelerGlow.position.copy(traveler.position);
        pointer.x += (pointer.tx - pointer.x) * .025;
        pointer.y += (pointer.ty - pointer.y) * .025;
        scroll.value += (scroll.target - scroll.value) * .025;
        camera.position.x = pointer.x;
        camera.position.y = 3.7 + pointer.y - scroll.value * .28;
        camera.position.z = 9.6 + scroll.value * 1.1;
        camera.lookAt(pointer.x * .3, 1.12 + pointer.y * .12 - scroll.value * .16, -1.9);
        atmosphereGlow.material.opacity = .18 + Math.sin(seconds * .4) * .035;
        markers.forEach(({ marker, ring, index }) => {
          const selected = selectedIndexRef.current === index;
          const pulse = selected ? 1 + Math.sin(seconds * 2.4) * .09 : 1;
          marker.scale.setScalar(pulse);
          marker.material.emissiveIntensity = selected ? 2.4 : 1.1;
          ring.rotation.z = seconds * (selected ? .3 : .12);
          ring.material.opacity = selected ? .96 : .5;
        });
      }
      renderer.render(scene, camera);
      if (!reducedMotion && !pausedRef.current && visible) animationFrame = window.requestAnimationFrame(render);
    };
    const start = () => {
      window.cancelAnimationFrame(animationFrame);
      if (active && visible && !reducedMotion && !pausedRef.current) animationFrame = window.requestAnimationFrame(render);
    };
    controlRef.current = {
      pause: () => {
        window.cancelAnimationFrame(animationFrame);
        renderer.render(scene, camera);
      },
      resume: () => {
        if (reducedMotion) renderer.render(scene, camera);
        else start();
      },
    };
    if ("IntersectionObserver" in window) {
      visibilityObserver = new IntersectionObserver(([entry]) => {
        visible = entry.isIntersecting;
        if (visible) start();
        else window.cancelAnimationFrame(animationFrame);
      }, { threshold: .01 });
      visibilityObserver.observe(container);
    }
    resize();
    renderer.render(scene, camera);
    if (!reducedMotion && !pausedRef.current) start();

    return () => {
      active = false;
      window.cancelAnimationFrame(animationFrame);
      resizeObserver?.disconnect();
      visibilityObserver?.disconnect();
      if (!("ResizeObserver" in window)) window.removeEventListener("resize", resize);
      window.removeEventListener("scroll", updateScroll);
      container.removeEventListener("pointermove", updatePointer);
      container.removeEventListener("pointerleave", resetPointer);
      container.removeEventListener("click", selectMarker);
      scene.traverse((object) => {
        object.geometry?.dispose();
        if (object.material) (Array.isArray(object.material) ? object.material : [object.material]).forEach((material) => material.dispose());
      });
      renderer.dispose();
      renderer.domElement.remove();
      controlRef.current = null;
    };
  }, []);

  return <div ref={containerRef} className="travel-scene" aria-hidden="true" />;
}
