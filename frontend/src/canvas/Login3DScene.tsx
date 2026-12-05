import { Suspense, useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Float } from '@react-three/drei';
import * as THREE from 'three';

function ArchitecturalSculpture() {
  const rootRef = useRef<THREE.Group>(null);
  const coreRef = useRef<THREE.Mesh>(null);
  const shellRef = useRef<THREE.Mesh>(null);
  const ringARef = useRef<THREE.Mesh>(null);
  const ringBRef = useRef<THREE.Mesh>(null);
  const ringCRef = useRef<THREE.Mesh>(null);

  useFrame((state, delta) => {
    const t = state.clock.getElapsedTime();

    // Subtle pointer parallax
    if (rootRef.current) {
      const targetX = state.pointer.x * 0.18;
      const targetY = state.pointer.y * 0.12;
      rootRef.current.rotation.y = THREE.MathUtils.lerp(rootRef.current.rotation.y, targetX, Math.min(1, delta * 2.5));
      rootRef.current.rotation.x = THREE.MathUtils.lerp(rootRef.current.rotation.x, -targetY, Math.min(1, delta * 2.5));
    }

    if (coreRef.current) {
      coreRef.current.rotation.y += delta * 0.16;
      coreRef.current.rotation.x = Math.sin(t * 0.35) * 0.15;
    }

    if (shellRef.current) {
      shellRef.current.rotation.y -= delta * 0.08;
      shellRef.current.rotation.z += delta * 0.05;
      const breathe = 1 + Math.sin(t * 0.8) * 0.025;
      shellRef.current.scale.setScalar(breathe);
    }

    if (ringARef.current) {
      ringARef.current.rotation.z += delta * 0.14;
      ringARef.current.rotation.x = Math.PI / 2.6 + Math.sin(t * 0.4) * 0.08;
    }
    if (ringBRef.current) {
      ringBRef.current.rotation.z -= delta * 0.11;
      ringBRef.current.rotation.y = Math.cos(t * 0.3) * 0.18;
    }
    if (ringCRef.current) {
      ringCRef.current.rotation.x += delta * 0.09;
    }
  });

  return (
    <group ref={rootRef} position={[0, 0, 0]}>
      <Float speed={1.1} rotationIntensity={0.08} floatIntensity={0.22}>
        {/* Precision Metallic Core */}
        <mesh ref={coreRef}>
          <icosahedronGeometry args={[1.05, 1]} />
          <meshStandardMaterial
            color="#1e2230"
            metalness={0.92}
            roughness={0.18}
            emissive="#4c62d4"
            emissiveIntensity={0.18}
          />
        </mesh>

        {/* Subtle Architectural Geodesic Lattice */}
        <mesh ref={shellRef}>
          <icosahedronGeometry args={[1.65, 2]} />
          <meshStandardMaterial
            color="#8fa2ff"
            wireframe
            transparent
            opacity={0.16}
            metalness={0.6}
            roughness={0.3}
          />
        </mesh>

        {/* Precision Gyroscopic Rings */}
        <mesh ref={ringARef} rotation={[Math.PI / 2.6, 0.25, 0]}>
          <torusGeometry args={[2.25, 0.012, 16, 160]} />
          <meshStandardMaterial
            color="#94a3b8"
            metalness={0.9}
            roughness={0.2}
            transparent
            opacity={0.55}
          />
        </mesh>

        <mesh ref={ringBRef} rotation={[1.1, -0.45, 0.2]}>
          <torusGeometry args={[2.65, 0.009, 16, 160]} />
          <meshStandardMaterial
            color="#8fa2ff"
            metalness={0.85}
            roughness={0.25}
            transparent
            opacity={0.38}
          />
        </mesh>

        <mesh ref={ringCRef} rotation={[-0.7, 0.6, 0]}>
          <torusGeometry args={[3.05, 0.007, 16, 160]} />
          <meshStandardMaterial
            color="#64748b"
            metalness={0.8}
            roughness={0.3}
            transparent
            opacity={0.25}
          />
        </mesh>
      </Float>
    </group>
  );
}

export function Login3DScene({ activeModel: _activeModel }: { activeModel?: string }) {
  return (
    <div className="login-3d-scene-canvas-container" aria-hidden="true">
      <Canvas
        camera={{ position: [0, 0.15, 6.2], fov: 38 }}
        dpr={[1, 1.5]}
        gl={{ antialias: true, alpha: true, powerPreference: 'high-performance' }}
      >
        <ambientLight intensity={0.45} />
        <directionalLight position={[6, 8, 6]} intensity={1.1} color="#f8fafc" />
        <directionalLight position={[-6, -3, 4]} intensity={0.65} color="#8fa2ff" />
        <pointLight position={[0, 4, -4]} intensity={6} color="#6fb3ff" />

        <Suspense fallback={null}>
          <ArchitecturalSculpture />
        </Suspense>
      </Canvas>
    </div>
  );
}

export default Login3DScene;
