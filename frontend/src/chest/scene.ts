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

import type { Rarity } from '@api/types';

import { coinGeometry, createChest, gold } from './models';

const SHOWS: Record<Rarity, { knocks: number; coins: number }> = {
  common: { knocks: 3, coins: 14 },
  rare: { knocks: 3, coins: 30 },
  epic: { knocks: 4, coins: 60 },
  legendary: { knocks: 4, coins: 140 },
};
const MAX_COINS = SHOWS.legendary.coins;
const HOP_PAUSE_MS = 2700;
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

/**
 * The daily chest. It only plays the show, the prize comes from the server.
 * It draws while something moves and sleeps the rest of the time, to save the battery.
 */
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
  private readonly onKnock: () => void;
  private frame = 0;
  private last = 0;
  private time = 0;
  private shake = 0;
  private flying = false;
  private destroyed = false;
  private nextHop?: ReturnType<typeof setTimeout>;

  /** `onKnock` is called on every blow, to feel it in the hand. */
  constructor(canvas: HTMLCanvasElement, onKnock: () => void) {
    this.onKnock = onKnock;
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
    document.addEventListener('visibilitychange', this.wake);
    canvas.addEventListener('webglcontextrestored', this.wake);
    this.wake();
    this.hopLater();
  }

  /** Shake, throw the lock off, open, and let the coins fly. */
  async open(rarity: Rarity): Promise<void> {
    const { knocks, coins } = SHOWS[rarity];
    this.stopHopping();
    if (!this.calm) {
      for (let i = 0; i < knocks; i++) await this.knock(i);
      await this.crouch();
      this.shake = 0.12;
    }
    this.onKnock();
    void this.throwLock();
    this.throwCoins(coins);
    await this.raiseLid();
  }

  /** Already opened today: the lid is up and there is nothing inside. */
  showEmpty(): void {
    const { lid, lock, inside, light } = this.chest;
    this.stopHopping();
    lid.rotation.x = LID_OPEN;
    lock.visible = false;
    light.intensity = 0;
    inside.color.set('#5a1a12');
    this.wake();
  }

  destroy(): void {
    this.destroyed = true;
    cancelAnimationFrame(this.frame);
    clearTimeout(this.nextHop);
    document.removeEventListener('visibilitychange', this.wake);
    this.renderer.domElement.removeEventListener('webglcontextrestored', this.wake);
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

  /** Everything that changes the picture calls this. The loop stops by itself. */
  private readonly wake = () => {
    if (this.frame || this.destroyed || document.hidden) return;
    this.last = performance.now();
    this.frame = requestAnimationFrame(this.loop);
  };

  private readonly loop = (now: number) => {
    this.frame = 0;
    const delta = Math.min(0.05, (now - this.last) / 1000);
    this.last = now;
    this.update(delta);
    this.renderer.render(this.scene, this.camera);
    const moving = this.tweens.size > 0 || this.flying || this.shake > 0;
    if (moving && !document.hidden) this.frame = requestAnimationFrame(this.loop);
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
    if (this.flying) this.moveCoins(delta);

    this.shake *= Math.exp(-7 * delta);
    if (this.shake < 0.0005) this.shake = 0;
    // Far enough for the open lid to fit, also on a narrow screen.
    const distance = Math.max(10.5, 9.2 / this.camera.aspect);
    this.camera.position.set(
      Math.sin(this.time * 60) * this.shake,
      1.6 + distance * 0.2 + Math.cos(this.time * 53) * this.shake,
      distance,
    );
    this.camera.lookAt(0, 1.6, 0);
  }

  /** Jumps up and falls back with a thud, each time harder. */
  private async knock(i: number) {
    const { body, lid } = this.chest;
    const power = 0.03 + i * 0.022;
    await this.tween(0.3, (k) => {
      const jump = Math.sin(k * Math.PI);
      body.position.y = jump * power * 5;
      body.rotation.z = Math.sin(k * Math.PI * 5) * power * (1 - k);
      lid.rotation.x = -jump * power * 2.2;
    });
    this.shake = 0.015 + i * 0.012;
    this.onKnock();
    await this.tween(0.2 - i * 0.04, () => {});
  }

  private crouch() {
    const { scale } = this.chest.body;
    return this.tween(0.4, (k) => scale.set(1 + 0.07 * k, 1 - 0.13 * k, 1 + 0.07 * k));
  }

  private throwLock() {
    const { lock } = this.chest;
    const { x, y, z } = lock.position.clone();
    return this.tween(1.1, (k) => {
      lock.position.set(x + k * 2.1, y + 3.4 * k - 5.2 * k * k, z + k * 1.7);
      lock.rotation.set(k * 9, k * 4, k * 6);
      lock.visible = k < 1;
    });
  }

  private raiseLid() {
    const { body, lid, light } = this.chest;
    return this.tween(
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

  private hopLater() {
    if (!this.calm) this.nextHop = setTimeout(() => void this.hop(), HOP_PAUSE_MS);
  }

  /** A small hop now and then: something inside wants out. */
  private async hop() {
    const { body } = this.chest;
    await this.tween(1.2, (k) => {
      const height = Math.sin(k * Math.PI) ** 4;
      body.position.y = height * 0.1;
      body.rotation.z = Math.sin(k * 36) * 0.02 * height;
    });
    this.hopLater();
  }

  private stopHopping() {
    const { body } = this.chest;
    clearTimeout(this.nextHop);
    this.tweens.clear();
    body.position.y = 0;
    body.rotation.z = 0;
  }

  private tween(length: number, step: Tween['step'], easing: Easing = linear) {
    return new Promise<void>((done) => {
      this.tweens.add({ start: this.time, length, step, easing, done });
      this.wake();
    });
  }

  private throwCoins(count: number) {
    if (this.calm) return;
    const { random, cos, sin, PI } = Math;
    this.coins.count = count;
    this.flying = true;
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
    this.flying = false;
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
      if (position.y > rest || speed.lengthSq() > 1e-4) this.flying = true;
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
    this.wake();
  }
}
