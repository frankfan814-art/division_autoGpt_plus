import Topbar from "../../../../../components/layout/Topbar";
import Section from "../../../../../components/common/Section";
import CharacterEditor from "../../../../../components/characters/CharacterEditor";
import { getCharacters } from "../../../../../lib/api/characters";

interface PageProps {
  params: { projectId: string };
}

export default async function CharactersPage({ params }: PageProps) {
  const characters = await getCharacters(params.projectId);

  return (
    <div className="space-y-10">
      <Topbar title="人物管理" subtitle="角色档案与状态概览。" />
      <Section title="角色列表" description="展示角色信息并支持快速编辑。">
        <div className="surface-card rounded-2xl p-6 shadow-card">
          {characters.length === 0 ? (
            <p className="text-sm text-muted">暂无角色记录</p>
          ) : (
            <CharacterEditor projectId={params.projectId} items={characters} />
          )}
        </div>
      </Section>
    </div>
  );
}
