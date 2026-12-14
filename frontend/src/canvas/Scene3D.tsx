import { Suspense, useRef, useEffect, useMemo } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { OrbitControls, Grid, useGLTF, Html, ContactShadows, Environment, Lightformer } from '@react-three/drei';
import * as THREE from 'three';
import type { RenderMode, CameraPreset, ViewportSettings } from '../types';

interface Scene3DProps {
  modelUrl: string | null;
  colliderUrl?: string | null;
  renderMode: RenderMode;
  autoRotate: boolean;
  lightIntensity: number;
  settings: ViewportSettings;
  cameraPreset: CameraPreset;
  resetTrigger: number;
}

function LoadingSpinner() {
  return (
    <Html center>
      <div className="canvas-loader-box">
        <div className="scan-line-sweep" />
        <div className="canvas-spinner-ring" />
        <div className="canvas-loader-text-group">
          <span className="canvas-loader-title">Synthesizing 3D Geometry</span>
          <span className="canvas-loader-sub">Running QEM optimization & 1024px PBR baking...</span>
        </div>
      </div>
    </Html>
  );
}

function ColliderOverlay({ url, scale }: { url: string; scale: number }) {
  const { scene } = useGLTF(url);
  const colliderScene = useMemo(() => {
    const c = scene.clone(true);
    const wireMat = new THREE.MeshBasicMaterial({
      color: '#34d399',
      wireframe: true,
      transparent: true,
      opacity: 0.45,
      depthTest: true
    });
    c.traverse((child) => {
      if ((child as THREE.Mesh).isMesh) {
        (child as THREE.Mesh).material = wireMat;
      }
    });
    return c;
  }, [scene]);

  return <primitive object={colliderScene} scale={scale} />;
}

function LoadedModel({
  url,
  colliderUrl,
  renderMode,
  settings
}: {
  url: string;
  colliderUrl?: string | null;
  renderMode: RenderMode;
  settings: ViewportSettings;
}) {
  const { scene } = useGLTF(url);
  const clonedScene = useMemo(() => scene.clone(true), [scene]);

  useEffect(() => {
    const wireOverlayTag = '__polygen_wire_overlay__';

    // Remove previous wireframe overlay children before applying new mode
    clonedScene.traverse((child) => {
      if (child.name === wireOverlayTag && child.parent) {
        child.parent.remove(child);
      }
    });

    clonedScene.traverse((child) => {
      if ((child as THREE.Mesh).isMesh && child.name !== wireOverlayTag) {
        const mesh = child as THREE.Mesh;
        mesh.castShadow = settings.showShadows;
        mesh.receiveShadow = settings.showShadows;

        const hasVertexColors = !!(mesh.geometry && mesh.geometry.attributes && mesh.geometry.attributes.color);

        if (renderMode === 'wireframe') {
          mesh.material = new THREE.MeshBasicMaterial({
            color: settings.wireframeColor || '#38bdf8',
            wireframe: true
          });
        } else if (renderMode === 'shaded') {
          mesh.material = new THREE.MeshStandardMaterial({
            color: settings.clayColor || '#cbd5e1',
            roughness: Math.max(0.1, Math.min(1.0, 0.55 * settings.roughnessMultiplier)),
            metalness: Math.max(0.0, Math.min(1.0, 0.1 * settings.metalnessMultiplier)),
            wireframe: false
          });
        } else {
          // PBR & PBR+Wire modes preserve Albedo, Normal, Roughness & Metalness maps
          const applyPbrTuning = (mat: THREE.Material) => {
            const std = (mat as THREE.MeshStandardMaterial).clone();
            std.wireframe = false;
            const hasAnyTexture = !!(std.map || std.normalMap || std.roughnessMap || std.metalnessMap);
            if (hasVertexColors && !std.map) {
              std.vertexColors = true;
            }
            if (hasAnyTexture) {
              std.roughness = Math.max(0.08, Math.min(1.0, (std.roughness ?? 1.0) * settings.roughnessMultiplier));
              std.metalness = Math.max(0.0, Math.min(1.0, (std.metalness ?? 1.0) * settings.metalnessMultiplier));
            } else {
              std.roughness = Math.max(0.15, Math.min(0.85, 0.4 * settings.roughnessMultiplier));
              std.metalness = Math.max(0.05, Math.min(0.85, 0.3 * settings.metalnessMultiplier));
            }
            std.envMapIntensity = settings.envIntensity ?? 0.85;
            std.needsUpdate = true;
            return std;
          };

          if (Array.isArray(mesh.material)) {
            mesh.material = mesh.material.map(applyPbrTuning);
          } else if (mesh.material) {
            mesh.material = applyPbrTuning(mesh.material);
          }

          // Add clean QEM topology wireframe overlay in 'overlay' mode
          if (renderMode === 'overlay') {
            const wireMat = new THREE.MeshBasicMaterial({
              color: settings.wireframeColor || '#8fa2ff',
              wireframe: true,
              transparent: true,
              opacity: 0.28,
              depthTest: true
            });
            const wireMesh = new THREE.Mesh(mesh.geometry, wireMat);
            wireMesh.name = wireOverlayTag;
            wireMesh.scale.setScalar(1.002);
            mesh.add(wireMesh);
          }
        }
      }
    });
  }, [clonedScene, renderMode, settings]);

  const groupRef = useRef<THREE.Group>(null);
  useFrame(({ clock }) => {
    if (groupRef.current) {
      const t = clock.getElapsedTime();
      groupRef.current.position.y = Math.sin(t * 1.2) * 0.025;
    }
  });

  const { normalizedScale, offsetX, verticalOffset, offsetZ, boundingBoxHelper } = useMemo(() => {
    const box = new THREE.Box3().setFromObject(clonedScene);
    const size = box.getSize(new THREE.Vector3());
    const center = box.getCenter(new THREE.Vector3());
    const maxDim = Math.max(size.x, size.y, size.z);
    const targetDim = 1.9;
    const scale = maxDim > 0.01 ? targetDim / maxDim : 1.0;

    const scaledBox = new THREE.Box3(
      new THREE.Vector3((box.min.x - center.x) * scale, 0, (box.min.z - center.z) * scale),
      new THREE.Vector3((box.max.x - center.x) * scale, size.y * scale, (box.max.z - center.z) * scale)
    );
    const helper = new THREE.Box3Helper(scaledBox, new THREE.Color('#8fa2ff'));

    return {
      normalizedScale: scale,
      offsetX: -center.x * scale,
      verticalOffset: -box.min.y * scale,
      offsetZ: -center.z * scale,
      boundingBoxHelper: helper
    };
  }, [clonedScene]);

  return (
    <group>
      <group position={[offsetX, verticalOffset, offsetZ]}>
        <group ref={groupRef}>
          <primitive object={clonedScene} scale={normalizedScale} />
          {settings.showCollider && colliderUrl && (
            <Suspense fallback={null}>
              <ColliderOverlay url={colliderUrl} scale={normalizedScale} />
            </Suspense>
          )}
        </group>
      </group>
      {settings.showBounds && <primitive object={boundingBoxHelper} />}
    </group>
  );
}

function CameraRig({
  preset,
  resetTrigger,
  autoRotate,
  turntableSpeed = 1.0
}: {
  preset: CameraPreset;
  resetTrigger: number;
  autoRotate: boolean;
  turntableSpeed?: number;
}) {
  const { camera } = useThree();
  const controlsRef = useRef<any>(null);

  useEffect(() => {
    if (controlsRef.current) {
      if (preset === 'front') {
        camera.position.set(0, 1.1, 4.4);
      } else if (preset === 'top') {
        camera.position.set(0, 5.2, 0.001);
      } else if (preset === 'side') {
        camera.position.set(4.4, 1.1, 0);
      } else if (preset === 'isometric') {
        camera.position.set(3.2, 2.8, 3.2);
      } else {
        camera.position.set(0, 1.2, 4.4);
      }
      camera.lookAt(0, 0.95, 0);
      controlsRef.current.target.set(0, 0.95, 0);
      controlsRef.current.update();
    }
  }, [preset, resetTrigger, camera]);

  return (
    <OrbitControls
      ref={controlsRef}
      makeDefault
      enableDamping
      dampingFactor={0.05}
      autoRotate={autoRotate}
      autoRotateSpeed={1.6 * turntableSpeed}
      minDistance={1.5}
      maxDistance={15}
      maxPolarAngle={Math.PI / 2 - 0.02}
    />
  );
}

function StudioPedestal() {
  return (
    <group position={[0, -0.02, 0]}>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <circleGeometry args={[1.42, 64]} />
        <meshStandardMaterial color="#101218" roughness={0.4} metalness={0.8} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.004, 0]}>
        <ringGeometry args={[1.38, 1.42, 64]} />
        <meshBasicMaterial color="#8fa2ff" transparent opacity={0.45} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
}

function HdriEnvironment({ preset = 'studio', intensity = 0.85 }: { preset?: string; intensity?: number }) {
  const palette =
    preset === 'sunset'
      ? { key: '#ffedd5', fill: '#fb923c', rim: '#c084fc', ground: '#451a03' }
      : preset === 'industrial'
        ? { key: '#e2e8f0', fill: '#94a3b8', rim: '#38bdf8', ground: '#0f172a' }
        : preset === 'night'
          ? { key: '#93c5fd', fill: '#6366f1', rim: '#38bdf8', ground: '#090d16' }
          : { key: '#ffffff', fill: '#dbeafe', rim: '#e0e7ff', ground: '#1e293b' };

  return (
    <Environment resolution={256} frames={1} environmentIntensity={intensity}>
      <Lightformer form="rect" intensity={2.2} color={palette.key} position={[0, 5, 2]} rotation={[Math.PI / 2, 0, 0]} scale={[8, 4, 1]} />
      <Lightformer form="rect" intensity={1.4} color={palette.fill} position={[-5, 2, 2]} rotation={[0, Math.PI / 2, 0]} scale={[6, 3, 1]} />
      <Lightformer form="rect" intensity={1.6} color={palette.rim} position={[5, 2, -4]} rotation={[0, -Math.PI / 2, 0]} scale={[6, 3, 1]} />
      <Lightformer form="ring" intensity={0.9} color={palette.ground} position={[0, -4, 0]} rotation={[-Math.PI / 2, 0, 0]} scale={10} />
    </Environment>
  );
}

export function Scene3D({
  modelUrl,
  colliderUrl,
  renderMode,
  autoRotate,
  lightIntensity,
  settings,
  cameraPreset,
  resetTrigger
}: Scene3DProps) {
  return (
    <div className="scene-container">
      <Canvas
        resize={{ debounce: 0, scroll: false }}
        shadows={settings.showShadows}
        camera={{ position: [0, 1.2, 4.4], fov: 38 }}
        gl={{
          antialias: true,
          preserveDrawingBuffer: true,
          toneMapping: THREE.ACESFilmicToneMapping,
          toneMappingExposure: 1.0
        }}
      >
        <HdriEnvironment
          preset={settings.hdriPreset || 'studio'}
          intensity={(settings.envIntensity ?? 0.85) * lightIntensity}
        />

        <ambientLight intensity={lightIntensity * 0.65} />
        <hemisphereLight args={['#ffffff', '#1e293b', lightIntensity * 0.6]} />

        <directionalLight
          position={[5, 9, 6]}
          intensity={lightIntensity * 1.4}
          castShadow={settings.showShadows}
          shadow-mapSize-width={2048}
          shadow-mapSize-height={2048}
          shadow-bias={-0.0001}
        />

        <directionalLight position={[-6, 6, -4]} intensity={lightIntensity * 0.75} color="#93c5fd" />
        <directionalLight position={[0, 6, -7]} intensity={lightIntensity * 0.85} color="#a855f7" />
        <pointLight position={[0, -2, 0]} intensity={lightIntensity * 0.35} color="#38bdf8" />

        <Suspense fallback={<LoadingSpinner />}>
          {modelUrl && (
            <>
              <LoadedModel
                key={modelUrl}
                url={modelUrl}
                colliderUrl={colliderUrl}
                renderMode={renderMode}
                settings={settings}
              />
              <StudioPedestal />
              <ContactShadows
                position={[0, 0, 0]}
                opacity={0.7}
                scale={7.5}
                blur={1.8}
                far={3.5}
              />
            </>
          )}
        </Suspense>

        {settings.showGrid && (
          <Grid
            renderOrder={-1}
            position={[0, -0.01, 0]}
            infiniteGrid
            cellSize={0.5}
            cellThickness={0.6}
            cellColor="#1e2638"
            sectionSize={2.5}
            sectionThickness={1.0}
            sectionColor="#334155"
            fadeDistance={30}
          />
        )}

        <CameraRig
          preset={cameraPreset}
          resetTrigger={resetTrigger}
          autoRotate={autoRotate}
          turntableSpeed={settings.turntableSpeed ?? 1.0}
        />
      </Canvas>
    </div>
  );
}

export default Scene3D;
