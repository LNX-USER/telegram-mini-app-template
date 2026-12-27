import {
  BoxGeometry,
  type BufferGeometry,
  CylinderGeometry,
  ExtrudeGeometry,
  Group,
  LatheGeometry,
  type Material,
  Mesh,
  MeshBasicMaterial,
  MeshPhysicalMaterial,
  PlaneGeometry,
  PointLight,
  Shape,
  SphereGeometry,
  Vector2,
} from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export const paint = (color: string) =>
  new MeshPhysicalMaterial({
    color,
    roughness: 0.38,
    clearcoat: 1,
    clearcoatRoughness: 0.18,
  });

export const gold = () =>
  new MeshPhysicalMaterial({
    color: '#ffc02b',
    metalness: 0.5,
    roughness: 0.3,
    clearcoat: 0.6,
  });

/** A coin lying flat, radius 1, with a raised rim and a star on both sides. */
export function coinGeometry(): BufferGeometry {
  const profile = [
    [0, -0.09],
    [0.76, -0.09],
    [0.8, -0.14],
    [0.95, -0.14],
    [1, -0.09],
    [1, 0.09],
    [0.95, 0.14],
    [0.8, 0.14],
    [0.76, 0.09],
    [0, 0.09],
  ].map(([x, y]) => new Vector2(x, y));
  const star = new Shape();
  for (let i = 0; i < 10; i++) {
    const radius = i % 2 ? 0.24 : 0.54;
    const angle = (i / 10) * Math.PI * 2 + Math.PI / 2;
    star[i ? 'lineTo' : 'moveTo'](Math.cos(angle) * radius, Math.sin(angle) * radius);
  }
  const relief = new ExtrudeGeometry(star, {
    depth: 0.2,
    bevelSize: 0.03,
    bevelThickness: 0.03,
    bevelSegments: 2,
  });
  relief.translate(0, 0, -0.1).rotateX(-Math.PI / 2);
  const body = new LatheGeometry(profile, 56);
  return mergeGeometries([body.toNonIndexed(), relief]);
}

function box(
  size: [number, number, number],
  material: Material,
  at: [number, number, number],
  radius = 0.07,
) {
  const mesh = new Mesh(new RoundedBoxGeometry(...size, 4, radius), material);
  mesh.position.set(...at);
  return mesh;
}

/** A half ring stretched along x: the lid and its bands. */
function arch(outer: number, inner: number, width: number, material: Material, x = 0) {
  const shape = new Shape();
  shape.absarc(0, 0, outer, 0, Math.PI);
  if (inner) shape.absarc(0, 0, inner, Math.PI, 0, true);
  const depth = width - 0.08;
  const geometry = new ExtrudeGeometry(shape, {
    depth,
    bevelThickness: 0.04,
    bevelSize: 0.03,
    bevelSegments: 3,
    curveSegments: 32,
  });
  geometry.translate(0, 0, -depth / 2).rotateY(Math.PI / 2);
  const mesh = new Mesh(geometry, material);
  mesh.position.x = x;
  return mesh;
}

const WIDTH = 2.9;
const HEIGHT = 1.25;
const DEPTH = 1.9;

export function createChest() {
  const wood = paint('#f0290f');
  const groove = paint('#b3231a');
  const metal = gold();
  const body = new Group();
  const middle = HEIGHT / 2 + 0.1;
  const front = DEPTH / 2;

  body.add(
    box([WIDTH, HEIGHT, 0.16], wood, [0, middle, front - 0.08]),
    box([WIDTH, HEIGHT, 0.16], wood, [0, middle, 0.08 - front]),
    box([0.16, HEIGHT, DEPTH], wood, [0.08 - WIDTH / 2, middle, 0]),
    box([0.16, HEIGHT, DEPTH], wood, [WIDTH / 2 - 0.08, middle, 0]),
    box([WIDTH + 0.14, 0.24, DEPTH + 0.14], metal, [0, 0.16, 0]),
    box([WIDTH + 0.08, 0.14, 0.24], metal, [0, HEIGHT + 0.04, front - 0.08]),
    box([WIDTH + 0.08, 0.14, 0.24], metal, [0, HEIGHT + 0.04, 0.08 - front]),
  );
  for (const y of [0.52, 0.86]) {
    body.add(box([WIDTH - 0.1, 0.03, 0.02], groove, [0, y, front], 0.01));
  }
  for (const x of [-0.95, 0.95]) {
    body.add(box([0.3, HEIGHT, 0.06], metal, [x, middle, front + 0.02], 0.03));
    for (const y of [0.45, 0.95]) {
      const rivet = new Mesh(new SphereGeometry(0.065, 16, 12), metal);
      rivet.position.set(x, y, front + 0.06);
      body.add(rivet);
    }
  }

  const inside = new MeshBasicMaterial({ color: '#fff3b0' });
  const glow = new Mesh(new PlaneGeometry(WIDTH - 0.3, DEPTH - 0.3), inside);
  glow.rotation.x = -Math.PI / 2;
  glow.position.y = HEIGHT - 0.25;
  body.add(glow);

  const lid = new Group();
  lid.position.set(0, HEIGHT + 0.13, -front);
  const top = new Group();
  top.position.z = front;
  top.scale.y = 0.86;
  top.add(
    arch(front, front - 0.14, WIDTH - 0.1, wood),
    arch(front, 0, 0.16, wood, 0.08 - WIDTH / 2),
    arch(front, 0, 0.16, wood, WIDTH / 2 - 0.08),
    arch(front + 0.05, front - 0.05, 0.3, metal, -0.95),
    arch(front + 0.05, front - 0.05, 0.3, metal, 0.95),
  );
  lid.add(top);
  body.add(lid);

  const lock = new Group();
  const hole = paint('#1d1233');
  const keyhole = new Mesh(new CylinderGeometry(0.09, 0.09, 0.03, 24), hole);
  keyhole.rotation.x = Math.PI / 2;
  keyhole.position.set(0, 0.06, 0.09);
  const slot = new Mesh(new BoxGeometry(0.07, 0.2, 0.03), hole);
  slot.position.set(0, -0.06, 0.09);
  lock.add(box([0.56, 0.6, 0.18], metal, [0, 0, 0], 0.09), keyhole, slot);
  lock.position.set(0, HEIGHT + 0.02, front + 0.1);
  body.add(lock);

  const light = new PointLight('#ffd76a', 0, 7);
  light.position.set(0, 2, 0.4);

  const group = new Group();
  group.add(body, light);
  group.rotation.y = -0.32;
  group.traverse((object) => {
    if (object instanceof Mesh && object !== glow) {
      object.castShadow = true;
      object.receiveShadow = true;
    }
  });
  return { group, body, lid, lock, light, inside };
}
