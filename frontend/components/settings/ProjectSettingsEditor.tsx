"use client";

import { useState } from "react";
import Section from "../common/Section";
import Toast from "../common/Toast";
import {
  updateArtifacts,
  updateCultivationSystem,
  updateFactionsSetting,
  updateGoldenFinger,
  updateProjectPositioning,
  updateStoryTheme,
  updateWorldRules,
} from "../../lib/api/settings";
import type {
  Artifacts,
  CultivationSystem,
  FactionsSetting,
  GoldenFinger,
  ProjectPositioning,
  StoryTheme,
  WorldRules,
} from "../../lib/api/settings";

interface ProjectSettingsEditorProps {
  projectId: string;
  positioning: ProjectPositioning;
  storyTheme: StoryTheme;
  worldRules: WorldRules;
  cultivationSystem: CultivationSystem;
  goldenFinger: GoldenFinger;
  artifacts: Artifacts;
  factions: FactionsSetting;
}

const stringifyJson = (value: unknown) => (value ? JSON.stringify(value, null, 2) : "");
const stringifyList = (value?: string[] | null) => (value ?? []).join("\n");
const parseList = (value: string) =>
  value
    .split(/[\n,]/)
    .map((item) => item.trim())
    .filter(Boolean);

function parseJson(value: string) {
  if (!value.trim()) {
    return null;
  }
  return JSON.parse(value);
}

export default function ProjectSettingsEditor({
  projectId,
  positioning,
  storyTheme,
  worldRules,
  cultivationSystem,
  goldenFinger,
  artifacts,
  factions,
}: ProjectSettingsEditorProps) {
  const [toast, setToast] = useState<{ message: string; type: "success" | "error" | "info" } | null>(null);
  const [saving, setSaving] = useState<Record<string, boolean>>({});

  const [targetAudience, setTargetAudience] = useState(stringifyJson(positioning.targetAudience));
  const [scale, setScale] = useState(stringifyJson(positioning.scale));
  const [restrictions, setRestrictions] = useState(stringifyJson(positioning.restrictions));
  const [style, setStyle] = useState(stringifyJson(positioning.style));
  const [qualityConstraints, setQualityConstraints] = useState(stringifyJson(positioning.qualityConstraints));

  const [themeMain, setThemeMain] = useState(storyTheme.themeMain ?? "");
  const [themeSub, setThemeSub] = useState(stringifyList(storyTheme.themeSub));
  const [coreConflict, setCoreConflict] = useState(storyTheme.coreConflict ?? "");
  const [storyTone, setStoryTone] = useState(storyTheme.storyTone ?? "");
  const [thematicElements, setThematicElements] = useState(stringifyList(storyTheme.thematicElements));

  const [worldOverview, setWorldOverview] = useState(worldRules.worldOverview ?? "");
  const [worldRulesJson, setWorldRulesJson] = useState(stringifyJson(worldRules.worldRules));
  const [geography, setGeography] = useState(stringifyJson(worldRules.geography));
  const [powerSystem, setPowerSystem] = useState(stringifyJson(worldRules.powerSystem));

  const [cultivationLevels, setCultivationLevels] = useState(stringifyJson(cultivationSystem.cultivationLevels));
  const [cultivationMethods, setCultivationMethods] = useState(stringifyJson(cultivationSystem.cultivationMethods));
  const [cultivationResources, setCultivationResources] = useState(stringifyJson(cultivationSystem.cultivationResources));

  const [goldenFingerType, setGoldenFingerType] = useState(goldenFinger.goldenFingerType ?? "");
  const [goldenFingerDescription, setGoldenFingerDescription] = useState(goldenFinger.goldenFingerDescription ?? "");
  const [goldenFingerOrigin, setGoldenFingerOrigin] = useState(goldenFinger.goldenFingerOrigin ?? "");
  const [goldenFingerAbilities, setGoldenFingerAbilities] = useState(stringifyJson(goldenFinger.goldenFingerAbilities));
  const [goldenFingerGrowthSystem, setGoldenFingerGrowthSystem] = useState(
    stringifyJson(goldenFinger.goldenFingerGrowthSystem),
  );

  const [artifactsJson, setArtifactsJson] = useState(stringifyJson(artifacts.artifacts));
  const [artifactCategories, setArtifactCategories] = useState(stringifyJson(artifacts.artifactCategories));

  const [factionsJson, setFactionsJson] = useState(stringifyJson(factions.factions));
  const [powerStructure, setPowerStructure] = useState(stringifyJson(factions.powerStructure));

  async function handleSave(section: string, action: () => Promise<void>) {
    setSaving((prev) => ({ ...prev, [section]: true }));
    try {
      await action();
      setToast({ message: "已保存", type: "success" });
    } catch (error) {
      setToast({ message: error instanceof Error ? error.message : "保存失败", type: "error" });
    } finally {
      setSaving((prev) => ({ ...prev, [section]: false }));
    }
  }

  return (
    <div className="space-y-10">
      <Section
        title="M01 项目定位"
        description="目标读者、规模、风格与质量约束。字段均为 JSON，可直接粘贴引擎输出。"
        action={
          <button
            onClick={() =>
              handleSave("m01", async () => {
                await updateProjectPositioning(projectId, {
                  targetAudience: parseJson(targetAudience),
                  scale: parseJson(scale),
                  restrictions: parseJson(restrictions),
                  style: parseJson(style),
                  qualityConstraints: parseJson(qualityConstraints),
                });
              })
            }
            disabled={saving.m01}
            className="badge"
          >
            {saving.m01 ? "保存中" : "保存 M01"}
          </button>
        }
      >
        <div className="surface-card rounded-2xl p-6 shadow-card space-y-4">
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={6}
            value={targetAudience}
            onChange={(event) => setTargetAudience(event.target.value)}
            placeholder='{"age_range": "18-28", "gender": "female"}'
          />
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={5}
            value={scale}
            onChange={(event) => setScale(event.target.value)}
            placeholder='{"chapters": 200, "word_target": 1500000}'
          />
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={4}
            value={restrictions}
            onChange={(event) => setRestrictions(event.target.value)}
            placeholder='{"topics": ["violence"], "rating": "PG-13"}'
          />
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={5}
            value={style}
            onChange={(event) => setStyle(event.target.value)}
            placeholder='{"narrative_style": "third-person"}'
          />
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={4}
            value={qualityConstraints}
            onChange={(event) => setQualityConstraints(event.target.value)}
            placeholder='{"consistency": "high", "pacing": "medium"}'
          />
        </div>
      </Section>

      <Section
        title="M02 故事主题"
        description="主题主线与冲突设置。支持多主题与核心元素。"
        action={
          <button
            onClick={() =>
              handleSave("m02", async () => {
                await updateStoryTheme(projectId, {
                  themeMain: themeMain || null,
                  themeSub: parseList(themeSub),
                  coreConflict: coreConflict || null,
                  storyTone: storyTone || null,
                  thematicElements: parseList(thematicElements),
                });
              })
            }
            disabled={saving.m02}
            className="badge"
          >
            {saving.m02 ? "保存中" : "保存 M02"}
          </button>
        }
      >
        <div className="surface-card rounded-2xl p-6 shadow-card space-y-4">
          <input
            className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            value={themeMain}
            onChange={(event) => setThemeMain(event.target.value)}
            placeholder="主题主线"
          />
          <textarea
            className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            rows={3}
            value={themeSub}
            onChange={(event) => setThemeSub(event.target.value)}
            placeholder="副主题（多行或逗号分隔）"
          />
          <input
            className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            value={coreConflict}
            onChange={(event) => setCoreConflict(event.target.value)}
            placeholder="核心冲突"
          />
          <input
            className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            value={storyTone}
            onChange={(event) => setStoryTone(event.target.value)}
            placeholder="故事基调"
          />
          <textarea
            className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            rows={3}
            value={thematicElements}
            onChange={(event) => setThematicElements(event.target.value)}
            placeholder="主题元素（多行或逗号分隔）"
          />
        </div>
      </Section>

      <Section
        title="M03 世界规则"
        description="世界观概要与规则体系，支持 JSON 结构。"
        action={
          <button
            onClick={() =>
              handleSave("m03", async () => {
                await updateWorldRules(projectId, {
                  worldOverview: worldOverview || null,
                  worldRules: parseJson(worldRulesJson),
                  geography: parseJson(geography),
                  powerSystem: parseJson(powerSystem),
                });
              })
            }
            disabled={saving.m03}
            className="badge"
          >
            {saving.m03 ? "保存中" : "保存 M03"}
          </button>
        }
      >
        <div className="surface-card rounded-2xl p-6 shadow-card space-y-4">
          <textarea
            className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            rows={3}
            value={worldOverview}
            onChange={(event) => setWorldOverview(event.target.value)}
            placeholder="世界观概要"
          />
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={5}
            value={worldRulesJson}
            onChange={(event) => setWorldRulesJson(event.target.value)}
            placeholder='{"taboos": [], "cosmology": {}}'
          />
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={5}
            value={geography}
            onChange={(event) => setGeography(event.target.value)}
            placeholder='{"regions": [], "capital": ""}'
          />
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={5}
            value={powerSystem}
            onChange={(event) => setPowerSystem(event.target.value)}
            placeholder='{"tiers": [], "rules": []}'
          />
        </div>
      </Section>

      <Section
        title="M04 修炼体系"
        description="修炼等级与方法，使用 JSON 描述结构。"
        action={
          <button
            onClick={() =>
              handleSave("m04", async () => {
                await updateCultivationSystem(projectId, {
                  cultivationLevels: parseJson(cultivationLevels),
                  cultivationMethods: parseJson(cultivationMethods),
                  cultivationResources: parseJson(cultivationResources),
                });
              })
            }
            disabled={saving.m04}
            className="badge"
          >
            {saving.m04 ? "保存中" : "保存 M04"}
          </button>
        }
      >
        <div className="surface-card rounded-2xl p-6 shadow-card space-y-4">
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={5}
            value={cultivationLevels}
            onChange={(event) => setCultivationLevels(event.target.value)}
            placeholder='[{"name": "筑基", "rank": 1}]'
          />
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={4}
            value={cultivationMethods}
            onChange={(event) => setCultivationMethods(event.target.value)}
            placeholder='{"schools": [], "techniques": []}'
          />
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={4}
            value={cultivationResources}
            onChange={(event) => setCultivationResources(event.target.value)}
            placeholder='{"resources": [], "requirements": []}'
          />
        </div>
      </Section>

      <Section
        title="M05 金手指"
        description="主角外挂与成长系统。"
        action={
          <button
            onClick={() =>
              handleSave("m05", async () => {
                await updateGoldenFinger(projectId, {
                  goldenFingerType: goldenFingerType || null,
                  goldenFingerDescription: goldenFingerDescription || null,
                  goldenFingerOrigin: goldenFingerOrigin || null,
                  goldenFingerAbilities: parseJson(goldenFingerAbilities),
                  goldenFingerGrowthSystem: parseJson(goldenFingerGrowthSystem),
                });
              })
            }
            disabled={saving.m05}
            className="badge"
          >
            {saving.m05 ? "保存中" : "保存 M05"}
          </button>
        }
      >
        <div className="surface-card rounded-2xl p-6 shadow-card space-y-4">
          <input
            className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            value={goldenFingerType}
            onChange={(event) => setGoldenFingerType(event.target.value)}
            placeholder="金手指类型"
          />
          <textarea
            className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            rows={2}
            value={goldenFingerDescription}
            onChange={(event) => setGoldenFingerDescription(event.target.value)}
            placeholder="金手指描述"
          />
          <input
            className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            value={goldenFingerOrigin}
            onChange={(event) => setGoldenFingerOrigin(event.target.value)}
            placeholder="金手指出处"
          />
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={4}
            value={goldenFingerAbilities}
            onChange={(event) => setGoldenFingerAbilities(event.target.value)}
            placeholder='[{"name": "时间暂停", "cost": "灵力"}]'
          />
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={4}
            value={goldenFingerGrowthSystem}
            onChange={(event) => setGoldenFingerGrowthSystem(event.target.value)}
            placeholder='{"stages": [], "unlock": []}'
          />
        </div>
      </Section>

      <Section
        title="M06 法宝体系"
        description="法宝列表与分类配置。"
        action={
          <button
            onClick={() =>
              handleSave("m06", async () => {
                await updateArtifacts(projectId, {
                  artifacts: parseJson(artifactsJson),
                  artifactCategories: parseJson(artifactCategories),
                });
              })
            }
            disabled={saving.m06}
            className="badge"
          >
            {saving.m06 ? "保存中" : "保存 M06"}
          </button>
        }
      >
        <div className="surface-card rounded-2xl p-6 shadow-card space-y-4">
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={5}
            value={artifactsJson}
            onChange={(event) => setArtifactsJson(event.target.value)}
            placeholder='[{"name": "玄天剑", "rank": "S"}]'
          />
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={4}
            value={artifactCategories}
            onChange={(event) => setArtifactCategories(event.target.value)}
            placeholder='{"types": ["武器", "法阵"]}'
          />
        </div>
      </Section>

      <Section
        title="M07 势力配置"
        description="势力列表与权力结构（JSON）。"
        action={
          <button
            onClick={() =>
              handleSave("m07", async () => {
                await updateFactionsSetting(projectId, {
                  factions: parseJson(factionsJson),
                  powerStructure: parseJson(powerStructure),
                });
              })
            }
            disabled={saving.m07}
            className="badge"
          >
            {saving.m07 ? "保存中" : "保存 M07"}
          </button>
        }
      >
        <div className="surface-card rounded-2xl p-6 shadow-card space-y-4">
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={5}
            value={factionsJson}
            onChange={(event) => setFactionsJson(event.target.value)}
            placeholder='[{"name": "天机阁", "type": "情报组织"}]'
          />
          <textarea
            className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-3 text-shell font-mono text-sm"
            rows={4}
            value={powerStructure}
            onChange={(event) => setPowerStructure(event.target.value)}
            placeholder='{"hierarchy": [], "alliances": []}'
          />
        </div>
      </Section>

      {toast ? (
        <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
      ) : null}
    </div>
  );
}
