export type Value = boolean | number | string;
export type Assignment = { variable: string; value: Value };
export type Domain = { id: number; name: string; description: string | null };
export type Agent = { id: number; name: string; description: string | null };
export type Variable = {
  id: number;
  code: string;
  name: string;
  type: "boolean" | "number" | "string";
  source_id: number | null;
  author: string | null;
};
export type Fact = Assignment & {
  id: number;
  agent_id: number;
  source_id: number | null;
  context_key: string | null;
  observed_at: string | null;
  author: string | null;
};
export type Rule = {
  archived_at?: string | null;
  superseded_by_id?: number | null;
  id: number;
  agent_id: number;
  source_id: number | null;
  quote: string;
  priority: number;
  author: string | null;
  conditions: { operator: "and" | "or"; items: Assignment[] };
  conclusions: Assignment[];
};
export type Source = {
  id: number;
  file_name: string;
  file_date: string;
  author: string | null;
  document_date: string | null;
};
export type Knowledge = {
  domain: Domain;
  agents: Agent[];
  sources: Source[];
  variables: Variable[];
  facts: Fact[];
  rules: Rule[];
  archived_rules: Rule[];
};
export type Finding = {
  kind: string;
  severity: string;
  rule_ids: number[];
  fact_ids?: number[];
  agent_ids?: number[];
  variable?: string;
  explanation: string;
  context_key?: string | null;
  observed_at?: string | null;
};
export type Step = {
  number: number;
  rule_id: number;
  agent_id: number;
  quote: string;
  conditions: Assignment[];
  conclusions: Assignment[];
};
export type RunResult = {
  run_id: number;
  mode: "forward" | "backward";
  status: string;
  goal?: Assignment;
  context_key: string | null;
  observed_at: string | null;
  memory: Record<string, Value>;
  steps: Step[];
  communications: {
    step: number;
    from_agent_id: number;
    to_agent_id: number;
    variable: string;
    value: Value;
    rule_id: number;
  }[];
  conflicts: { variable: string; explanation: string; rule_ids?: number[] }[];
  checks?: {
    variable: string;
    rule_id?: number;
    status: string;
    explanation?: string;
  }[];
  variables: Variable[];
  agents: Agent[];
  sources: Source[];
  extracted_facts?: Assignment[];
  unrecognized?: string[];
};
export type ModelAnswer = {
  metadata?: {
    domain_name?: string | null;
    author?: string | null;
    document_date?: string | null;
  };
  variables: { id: string; name: string; type: string }[];
  facts: Assignment[];
  rules: Omit<Rule, "id" | "agent_id" | "source_id" | "author" | "priority">[];
  unprocessed_fragments?: { quote: string; reason: string }[];
};
export type ExtractionReport = {
  attempts: number;
  corrections: { path: string; from: string; to: string }[];
};
export type ExtractionResponse = {
  answer: ModelAnswer;
  processing?: ExtractionReport;
};
export type Example = {
  id: string;
  name: string;
  agent_name: string;
  text?: string;
  file_name?: string;
  answer?: ModelAnswer;
};
export type HistoryItem = {
  id: number;
  domain_id: number;
  mode: string;
  question: string | null;
  created_at: string;
  result: RunResult;
};
