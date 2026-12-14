import React, { useState } from 'react';
import { ArrowRight } from 'lucide-react';

export interface PromptShowcaseItem {
  id: string;
  title: string;
  category: 'Vehicles' | 'Products' | 'Weapons' | 'Architecture' | 'Furniture' | 'Robotics';
  prompt: string;
  style: string;
  targetFaces: number;
}

export const SHOWCASE_PROMPTS: PromptShowcaseItem[] = [
  {
    id: 'vintage-camera',
    title: 'Vintage SLR Rangefinder',
    category: 'Products',
    prompt: 'A vintage DSLR rangefinder camera with brushed metal body, multi-element glass lens, and leather grip',
    style: 'Realistic PBR',
    targetFaces: 10000
  },
  {
    id: 'acoustic-guitar',
    title: 'Acoustic Rosewood Guitar',
    category: 'Products',
    prompt: 'A handcrafted acoustic guitar with spruce top, rosewood fretboard, sound hole, and tuning pegs',
    style: 'Realistic PBR',
    targetFaces: 10000
  },
  {
    id: 'classic-watch',
    title: 'Chronograph Wristwatch',
    category: 'Products',
    prompt: 'A luxury mechanical chronograph wristwatch with brushed steel bezel, crown, and sapphire dial',
    style: 'Realistic PBR',
    targetFaces: 10000
  },
  {
    id: 'sports-car',
    title: 'Aerodynamic Sports Coupe',
    category: 'Vehicles',
    prompt: 'A sleek futuristic sports car with carbon splitters and alloy wheels',
    style: 'Realistic PBR',
    targetFaces: 10000
  },
  {
    id: 'surveillance-drone',
    title: 'Quad-Rotor Reconnaissance Drone',
    category: 'Vehicles',
    prompt: 'A tactical quad-rotor drone with carbon-fiber arms and optical sensor dome',
    style: 'Sci-Fi Cyber',
    targetFaces: 10000
  },
  {
    id: 'damascus-katana',
    title: 'Damascus Steel Katana',
    category: 'Weapons',
    prompt: 'A Japanese katana with folded steel blade and wrapped hilt',
    style: 'Realistic PBR',
    targetFaces: 10000
  },
  {
    id: 'medieval-broadsword',
    title: 'Medieval Broadsword',
    category: 'Weapons',
    prompt: 'A weathered medieval broadsword with steel crossguard and leather grip',
    style: 'Realistic PBR',
    targetFaces: 8000
  },
  {
    id: 'bipedal-mech',
    title: 'Articulated Bipedal Mech',
    category: 'Robotics',
    prompt: 'A heavy bipedal mech with armored torso, hydraulic legs, and shoulder pods',
    style: 'Sci-Fi Cyber',
    targetFaces: 15000
  },
  {
    id: 'robotic-arm',
    title: '6-Axis Robotic Arm',
    category: 'Robotics',
    prompt: 'An industrial 6-axis robotic arm with articulated joints and precision gripper',
    style: 'Low Poly CAD',
    targetFaces: 10000
  },
  {
    id: 'wooden-table',
    title: 'Carved Wooden Dining Table',
    category: 'Furniture',
    prompt: 'A round wooden dining table with four carved oak legs',
    style: 'Realistic PBR',
    targetFaces: 6000
  },
  {
    id: 'task-chair',
    title: 'Ergonomic Studio Chair',
    category: 'Furniture',
    prompt: 'A modern ergonomic office chair with lumbar support and aluminum base',
    style: 'Low Poly CAD',
    targetFaces: 8000
  },
  {
    id: 'castle-tower',
    title: 'Stone Castle Watchtower',
    category: 'Architecture',
    prompt: 'A medieval stone castle tower with battlements and arched doorway',
    style: 'Antique Bronze',
    targetFaces: 10000
  }
];

interface ExploreViewProps {
  onSelectPrompt: (prompt: string, style: string, faces: number) => void;
}

export function ExploreView({ onSelectPrompt }: ExploreViewProps) {
  const [selectedCategory, setSelectedCategory] = useState<string>('All');

  const categories = ['All', 'Products', 'Vehicles', 'Weapons', 'Robotics', 'Furniture', 'Architecture'];

  const filtered = selectedCategory === 'All'
    ? SHOWCASE_PROMPTS
    : SHOWCASE_PROMPTS.filter((item) => item.category === selectedCategory);

  return (
    <div className="wrap route">
      <div className="phead">
        <div>
          <span className="eyebrow">Samples</span>
          <h1>Sample 3D Models</h1>
          <p className="lede">
            Select any sample below to generate and inspect its 3D model in the Studio.
          </p>
        </div>

        <div className="phead__aside">
          <div className="board-filter-tabs">
            {categories.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setSelectedCategory(cat)}
                className={`board-filter-tab ${selectedCategory === cat ? 'is-on' : ''}`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="board-grid">
        {filtered.map((item, idx) => (
          <article
            key={item.id}
            className="board-card stagger-item"
            style={{ '--stagger': Math.min(idx, 12) } as React.CSSProperties}
          >
            <div className="board-card-head">
              <div>
                <span className="board-card-k">{item.category}</span>
                <h3 className="board-card-title">{item.title}</h3>
              </div>
              <span className="board-meta-chip num">{(item.targetFaces / 1000)}k tris</span>
            </div>

            <p className="board-card-prompt">{item.prompt}</p>

            <div className="board-card-foot">
              <span className="board-meta-chip">{item.style}</span>

              <button
                type="button"
                onClick={() => onSelectPrompt(item.prompt, item.style, item.targetFaces)}
                className="board-primary-btn glossy-btn"
              >
                <span>Generate 3D</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}

export default ExploreView;
