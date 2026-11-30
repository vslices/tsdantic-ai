export interface ResearchRequest {
  /** @minLength 1 */
  question: string;
  mode?: 'brief' | 'detailed';
}

interface Finding {
  /** @minLength 1 */
  claim: string;
  evidence: string;
  /** @minimum 0 @maximum 1 */
  confidence: number;
}

export interface ResearchResult {
  findings: Finding[];
  unresolved: string[];
  status: 'complete' | 'partial';
}
