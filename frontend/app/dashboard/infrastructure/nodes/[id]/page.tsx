import { NodeDetail } from "@/components/nodes/detail";
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <NodeDetail nodeId={id} admin={false} />;
}
