import {
  DirectionalLight,
  InstancedMesh,
  Mesh,
  NeutralToneMapping,
  Object3D,
  PerspectiveCamera,
  PlaneGeometry,
  PMREMGenerator,
  Scene,
  ShadowMaterial,
  Vector3,
  WebGLRenderer,
} from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

import type { Rarity } from '@/api/types';

import { coinGeometry, createChest, gold } from './models';

const COINS: Record<Rarity, number> = {
  common: 14,
  rare: 30,
  epic: 60,
  legendary: 140,
};
const MAX_COINS = COINS.legendary;
const LID_OPEN = -1.95;
const GRAVITY = 9;
const COIN_SIZE = 0.19;

type Easing = (k: number) => number;
const linear: Easing = (k) => k;

const overshoot: Easing = (k) => 1 + 2.7 * (k - 1) ** 3 + 1.7 * (k - 1) ** 2;

interface Tween {
  start: number;
  length: number;
  step: (eased: number, raw: number) => void;
  easing: Easing;
  done: () => void;
}

export interface ChestOptions {
  /** Felt on every knock of the lid, stronger with each one. */
  onKnock?: (strength: number) => void;
}

/** The daily chest. It only plays the show, the prize comes from the server. */
export class ChestScene {
  private readonly renderer: WebGLRenderer;
  private readonly scene = new Scene();
  private readonly camera = new PerspectiveCamera(30, 1, 0.1, 60);
  private readonly chest = createChest();
  private readonly coins = new InstancedMesh(coinGeometry(), gold(), MAX_COINS);
  private readonly flights = Array.from({ length: MAX_COINS }, () => ({
    position: new Vector3(),
    speed: new Vector3(),
    spin: new Vector3(),
    turn: new Vector3(),
  }));
  private readonly dummy = new Object3D();
  private readonly tweens = new Set<Tween>();
  private readonly resizer: ResizeObserver;
  private readonly calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  private readonly options: ChestOptions;
  private frame = 0;
  private last = 0;
  private time = 0;
  private shake = 0;
  private sleeping = false;

  constructor(canvas: HTMLCanvasElement, options: ChestOptions = {}) {
    this.options = options;
    this.renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.renderer.toneMapping = NeutralToneMapping;
    this.renderer.shadowMap.enabled = true;

    const room = new PMREMGenerator(this.renderer);
    this.scene.environment = room.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.6;
    room.dispose();

    const sun = new DirectionalLight('#fff4e0', 1.9);
    sun.position.set(-4, 8, 7);
    sun.castShadow = true;
    sun.shadow.mapSize.set(1024, 1024);
    sun.shadow.normalBias = 0.03;
    Object.assign(sun.shadow.camera, { left: -5, right: 5, top: 6, bottom: -4 });

    const floor = new Mesh(
      new PlaneGeometry(40, 40),
      new ShadowMaterial({ opacity: 0.3 }),
    );
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;

    this.coins.count = 0;
    this.coins.frustumCulled = false;
    this.coins.castShadow = true;
    this.scene.add(sun, floor, this.chest.group, this.coins);

    this.resizer = new ResizeObserver(() => this.resize());
    this.resizer.observe(canvas);
    this.resize();
    document.addEventListener('visibilitychange', this.onVisibility);
    this.onVisibility();
  }

  /** Shake, throw the lock off, open, and let the coins fly. */
  async open(rarity: Rarity): Promise<void> {
    const { body, lid, lock, light } = this.chest;
    this.sleeping = true;
    body.position.y = 0;
    body.rotation.z = 0;

    const knocks = this.calm ? 0 : rarity === 'epic' || rarity === 'legendary' ? 4 : 3;
    for (let i = 0; i < knocks; i++) {
      const power = 0.03 + i * 0.022;
      await this.tween(0.3, (_, k) => {
        const jump = Math.sin(k * Math.PI);
        body.position.y = jump * power * 5;
        body.rotation.z = Math.sin(k * Math.PI * 5) * power * (1 - k);
        lid.rotation.x = -jump * power * 2.2;
      });
      this.shake = 0.015 + i * 0.012;
      this.options.onKnock?.(i);
      await this.tween(0.2 - i * 0.04, () => {});
    }

    if (!this.calm) {
      await this.tween(0.4, (k) =>
        body.scale.set(1 + 0.07 * k, 1 - 0.13 * k, 1 + 0.07 * k),
      );
      this.shake = 0.12;
    }
    this.options.onKnock?.(knocks);

    const from = lock.position.clone();
    void this.tween(1.1, (k) => {
      lock.position.set(
        from.x + k * 2.1,
        from.y + 3.4 * k - 5.2 * k * k,
        from.z + k * 1.7,
      );
      lock.rotation.set(k * 9, k * 4, k * 6);
      lock.visible = k < 1;
    });
    this.throwCoins(COINS[rarity]);
    await this.tween(
      this.calm ? 0.01 : 0.55,
      (k, raw) => {
        const stretch = Math.sin(raw * Math.PI) * 0.14;
        lid.rotation.x = LID_OPEN * k;
        body.scale.set(1 - stretch / 2, 1 + stretch, 1 - stretch / 2);
        light.intensity = 26 * Math.min(1, raw * 3);
      },
      overshoot,
    );
  }

  /** Already opened today: the lid is up and there is nothing inside. */
  showEmpty(): void {
    const { lid, lock, inside, light } = this.chest;
    this.sleeping = true;
    lid.rotation.x = LID_OPEN;
    lock.visible = false;
    light.intensity = 0;
    inside.color.set('#5a1a12');
  }

  destroy(): void {
    cancelAnimationFrame(this.frame);
    document.removeEventListener('visibilitychange', this.onVisibility);
    this.resizer.disconnect();
    this.scene.traverse((object) => {
      if (!(object instanceof Mesh)) return;
      const mesh = object as Mesh;
      mesh.geometry.dispose();
      for (const material of [mesh.material].flat()) material.dispose();
    });
    this.scene.environment?.dispose();
    this.renderer.dispose();
  }

  private readonly onVisibility = () => {
    cancelAnimationFrame(this.frame);
    if (document.hidden) return;
    this.last = performance.now();
    this.frame = requestAnimationFrame(this.loop);
  };

  private readonly loop = (now: number) => {
    this.frame = requestAnimationFrame(this.loop);
    const delta = Math.min(0.05, (now - this.last) / 1000);
    this.last = now;
    this.update(delta);
    this.renderer.render(this.scene, this.camera);
  };

  private update(delta: number) {
    this.time += delta;
    for (const tween of [...this.tweens]) {
      const k = Math.min(1, (this.time - tween.start) / tween.length);
      tween.step(tween.easing(k), k);
      if (k === 1) {
        this.tweens.delete(tween);
        tween.done();
      }
    }
    if (!this.sleeping && !this.calm) {
      // A small hop now and then: something inside wants out.
      const hop = Math.max(0, Math.sin(this.time * 1.6)) ** 12;
      this.chest.body.position.y = hop * 0.1;
      this.chest.body.rotation.z = Math.sin(this.time * 30) * 0.02 * hop;
    }
    this.moveCoins(delta);

    this.shake *= Math.exp(-7 * delta);
    // Far enough for the open lid to fit, also on a narrow screen.
    const distance = Math.max(10.5, 9.2 / this.camera.aspect);
    this.camera.position.set(
      Math.sin(this.time * 60) * this.shake,
      1.6 + distance * 0.2 + Math.cos(this.time * 53) * this.shake,
      distance,
    );
    this.camera.lookAt(0, 1.6, 0);
  }

  private tween(length: number, step: Tween['step'], easing: Easing = linear) {
    return new Promise<void>((done) => {
      this.tweens.add({ start: this.time, length, step, easing, done });
    });
  }

  private throwCoins(count: number) {
    if (this.calm) return;
    const { random, cos, sin, PI } = Math;
    this.coins.count = count;
    for (const flight of this.flights) {
      const angle = random() * PI * 2;
      const reach = 0.4 + random() * 2.2;
      flight.position.set(random() - 0.5, 1 + random() * 0.4, random() * 0.6 - 0.3);
      flight.speed.set(
        cos(angle) * reach,
        5 + random() * 3.5,
        sin(angle) * reach * 0.8 + 0.8,
      );
      flight.turn.set(random() * 6, random() * 6, 0);
      flight.spin.set(random() * 14 - 7, random() * 6 - 3, 0);
    }
  }

  private moveCoins(delta: number) {
    const rest = COIN_SIZE * 0.14;
    for (let i = 0; i < this.coins.count; i++) {
      const { position, speed, spin, turn } = this.flights[i];
      speed.y -= GRAVITY * delta;
      position.addScaledVector(speed, delta);
      if (position.y > rest) {
        turn.addScaledVector(spin, delta);
      } else {
        position.y = rest;
        const bounce = -speed.y * 0.35;
        speed.set(speed.x * 0.55, bounce > 0.6 ? bounce : 0, speed.z * 0.55);
        turn.x = turn.z = 0;
      }
      this.dummy.position.copy(position);
      this.dummy.rotation.set(turn.x, turn.y, turn.z);
      this.dummy.scale.setScalar(COIN_SIZE);
      this.dummy.updateMatrix();
      this.coins.setMatrixAt(i, this.dummy.matrix);
    }
    this.coins.instanceMatrix.needsUpdate = true;
  }

  private resize() {
    const { clientWidth, clientHeight } = this.renderer.domElement;
    if (!clientWidth || !clientHeight) return;
    this.renderer.setSize(clientWidth, clientHeight, false);
    this.camera.aspect = clientWidth / clientHeight;
    this.camera.updateProjectionMatrix();
  }
}
