import Topbar from "../../../../../components/layout/Topbar";
import ProjectSettingsEditor from "../../../../../components/settings/ProjectSettingsEditor";
import {
  getArtifacts,
  getCultivationSystem,
  getFactionsSetting,
  getGoldenFinger,
  getProjectPositioning,
  getStoryTheme,
  getWorldRules,
} from "../../../../../lib/api/settings";

interface PageProps {
  params: { projectId: string };
}

export default async function ProjectSettingsPage({ params }: PageProps) {
  const [
    positioning,
    storyTheme,
    worldRules,
    cultivationSystem,
    goldenFinger,
    artifacts,
    factions,
  ] = await Promise.all([
    getProjectPositioning(params.projectId),
    getStoryTheme(params.projectId),
    getWorldRules(params.projectId),
    getCultivationSystem(params.projectId),
    getGoldenFinger(params.projectId),
    getArtifacts(params.projectId),
    getFactionsSetting(params.projectId),
  ]);

  return (
    <div className="space-y-10">
      <Topbar title="基础设定" subtitle="管理 M01-M07 设定输出与 Prompt 调试。" />
      <ProjectSettingsEditor
        projectId={params.projectId}
        positioning={positioning}
        storyTheme={storyTheme}
        worldRules={worldRules}
        cultivationSystem={cultivationSystem}
        goldenFinger={goldenFinger}
        artifacts={artifacts}
        factions={factions}
      />
    </div>
  );
}
