"use client";

import { Canvas, useFrame } from "@react-three/fiber";
import { useMemo, useRef } from "react";
import {
  AdditiveBlending,
  BackSide,
  type Mesh,
  type ShaderMaterial,
} from "three";
import type { Motion } from "./motion";

const vertex = /* glsl */ `
  uniform float uPhase;
  uniform float uWobble;
  varying vec3 vNormal;
  varying vec3 vView;
  varying float vMix;
  void main() {
    float n = sin(position.x * 3.0 + uPhase) * sin(position.y * 4.0 + uPhase * 1.3)
      * sin(position.z * 3.0 + uPhase * 0.7);
    vec4 mv = modelViewMatrix * vec4(position + normal * n * uWobble, 1.0);
    vNormal = normalize(normalMatrix * normal);
    vView = normalize(-mv.xyz);
    vMix = clamp(position.y * 0.5 + 0.5 + n * 0.35, 0.0, 1.0);
    gl_Position = projectionMatrix * mv;
  }
`;

const fragment = /* glsl */ `
  uniform float uGlow;
  varying vec3 vNormal;
  varying vec3 vView;
  varying float vMix;
  void main() {
    vec3 teal = vec3(0.18, 0.83, 0.75);
    vec3 lavender = vec3(0.72, 0.65, 1.0);
    float rim = pow(1.0 - max(dot(vNormal, vView), 0.0), 2.0);
    vec3 color = mix(teal, lavender, vMix) * (0.65 + 0.35 * uGlow) + rim * 0.55;
    gl_FragColor = vec4(color, 1.0);
  }
`;

const haloFragment = /* glsl */ `
  uniform float uGlow;
  varying vec3 vNormal;
  varying vec3 vView;
  varying float vMix;
  void main() {
    float edge = pow(abs(dot(vNormal, vView)), 2.5);
    vec3 color = mix(vec3(0.18, 0.83, 0.75), vec3(0.72, 0.65, 1.0), vMix);
    gl_FragColor = vec4(color, edge * 0.7 * uGlow);
  }
`;

const makeUniforms = () => ({
  uPhase: { value: 0 },
  uWobble: { value: 0 },
  uGlow: { value: 1 },
});

function Body({ motion }: { motion: Motion }) {
  const group = useRef<Mesh>(null);
  const core = useRef<ShaderMaterial>(null);
  const halo = useRef<ShaderMaterial>(null);
  const current = useRef({ ...motion, phase: 0 });
  const uniforms = useMemo(() => [makeUniforms(), makeUniforms()], []);

  useFrame((_, delta) => {
    const now = current.current;
    const step = Math.min(delta, 0.1);
    // Ease between states so nothing flashes or jumps.
    const ease = Math.min(step * 3, 1);
    now.speed += (motion.speed - now.speed) * ease;
    now.wobble += (motion.wobble - now.wobble) * ease;
    now.glow += (motion.glow - now.glow) * ease;
    now.scale += (motion.scale - now.scale) * ease;
    now.phase += step * now.speed;
    for (const material of [core.current, halo.current]) {
      if (!material) continue;
      material.uniforms.uPhase.value = now.phase;
      material.uniforms.uWobble.value = now.wobble;
      material.uniforms.uGlow.value = now.glow;
    }
    group.current?.scale.setScalar(
      now.scale * (1 + Math.sin(now.phase) * 0.02),
    );
  });

  return (
    <mesh ref={group}>
      <icosahedronGeometry args={[1, 24]} />
      <shaderMaterial
        ref={core}
        vertexShader={vertex}
        fragmentShader={fragment}
        uniforms={uniforms[0]}
      />
      <mesh scale={1.35}>
        <sphereGeometry args={[1, 32, 32]} />
        <shaderMaterial
          ref={halo}
          vertexShader={vertex}
          fragmentShader={haloFragment}
          uniforms={uniforms[1]}
          side={BackSide}
          blending={AdditiveBlending}
          transparent
          depthWrite={false}
        />
      </mesh>
    </mesh>
  );
}

export default function Orb({ motion }: { motion: Motion }) {
  return (
    <Canvas
      camera={{ position: [0, 0, 4], fov: 45 }}
      dpr={[1, 1.5]}
      gl={{ alpha: true }}
    >
      <Body motion={motion} />
    </Canvas>
  );
}
