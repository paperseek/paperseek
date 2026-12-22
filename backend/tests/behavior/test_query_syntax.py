from __future__ import annotations

import asyncio
import json
import unittest
from pathlib import Path

from fixtures.query import FixtureLLM
from paperseek_core import query_compiler, query_parsing
from paperseek_core.models import ConceptGroup, QueryView
from paperseek_core.prompts_zh import SYSTEM_SEARCH_INTENT_ANALYSIS_ZH
from paperseek_core.query_parsing import parse_search_plan
from paperseek_core.query_planning import QueryPlanner

PARSING_QUESTION = "Compare transparent AI systems without robotics."


class QueryParsingContract(unittest.TestCase):
    def test_search_plan_accepts_fences_embedded_braces_and_filters_machine_fields(self) -> None:
        payload = {
            "intent": "Transparent {AI} comparison",
            "question_type": "unknown-machine-value",
            "unknown_plan_field": "discarded",
            "query_views": [
                {
                    "name": "Direct View",
                    "purpose": 'Compare "audit {evidence}"',
                    "concept_groups": [
                        {
                            "label": "Transparency",
                            "terms": ["transparent AI"],
                            "required": True,
                            "unknown_group_field": "discarded",
                        }
                    ],
                    "exclusions": ["robotics", "healthcare"],
                    "unknown_view_field": "discarded",
                },
                "discard this non-object",
            ],
        }
        encoded = json.dumps(payload)
        raw = f"preface\n{encoded}\ntrailing prose"
        fenced = f"```json\n{encoded}\n```"

        plan = query_parsing.parse_search_plan(raw, PARSING_QUESTION)
        fenced_plan = query_parsing.parse_search_plan(fenced, PARSING_QUESTION)

        self.assertIsNotNone(plan)
        self.assertIsNotNone(fenced_plan)
        assert plan is not None
        assert fenced_plan is not None
        self.assertEqual(fenced_plan, plan)
        self.assertEqual(plan.intent, "Transparent {AI} comparison")
        self.assertEqual(plan.question_type, "comparison")
        self.assertEqual(len(plan.query_views), 1)
        self.assertEqual(plan.query_views[0].view_id, "direct_view")
        self.assertEqual(plan.query_views[0].exclusions, ["robotics"])
        self.assertEqual(plan.query_views[0].concept_groups[0].terms, ["transparent AI"])

    def test_invalid_search_plan_shapes_remain_none(self) -> None:
        for raw in ("", "[]", "prefix {not-json} suffix", 'prefix {"intent": "open"'):
            with self.subTest(raw=raw):
                self.assertIsNone(query_parsing.parse_search_plan(raw, PARSING_QUESTION))

    def test_query_proposal_aliases_nested_values_and_rationale_order_are_stable(self) -> None:
        raw = (
            "model note before "
            + json.dumps(
                {
                    "search_query": {"query": 'all:"audit {evidence}"'},
                    "rationale": ["first", "second"],
                    "adjustment": "tighten scope",
                }
            )
            + " model note after"
        )

        self.assertEqual(
            query_parsing.parse_query_proposal(raw),
            ('all:"audit {evidence}"', "first; second\ntighten scope"),
        )
        for invalid in ("", "[]", "```json\n{broken}\n```"):
            with self.subTest(invalid=invalid):
                self.assertEqual(query_parsing.parse_query_proposal(invalid), ("", ""))


ROOT = Path(__file__).resolve().parents[3]


QUESTION = "How do transparent AI decision systems affect accountability in public agencies?"


class QueryValidationCompilerContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.plan = parse_search_plan(
            (ROOT / "tests" / "fixtures" / "llm" / "intent_search_plan.json").read_text(
                encoding="utf-8"
            ),
            QUESTION,
        )
        assert cls.plan is not None

    def test_source_compilers_remain_exact(self) -> None:
        expected = {
            "arxiv": '(all:"AI decision systems" OR all:"automated decision systems") AND (all:accountability OR all:"algorithmic accountability")',
            "crossref": "AI decision systems automated decision systems accountability algorithmic accountability",
            "datacite": '("AI decision systems" OR "automated decision systems") AND ("accountability" OR "algorithmic accountability")',
            "googlescholar": '("AI decision systems" OR "automated decision systems") (accountability OR "algorithmic accountability")',
            "openalex": '("AI decision systems" OR "automated decision systems") AND (accountability OR "algorithmic accountability")',
            "paperhub": '"AI decision systems" OR "automated decision systems" accountability OR "algorithmic accountability"',
            "pubmed": '("AI decision systems"[Title/Abstract] OR "automated decision systems"[Title/Abstract]) AND (accountability[Title/Abstract] OR "algorithmic accountability"[Title/Abstract])',
            "semanticscholar": "AI decision systems automated decision systems accountability algorithmic accountability",
            "wos": 'TS=(("AI decision systems" OR "automated decision systems") AND (accountability OR "algorithmic accountability"))',
        }

        for source, query in expected.items():
            with self.subTest(source=source):
                compiled = query_compiler.compile_query_view(source, self.plan.query_views[0])
                self.assertEqual(compiled.query, query)
                self.assertTrue(query_compiler.validate_source_query(source, query).ok)

    def test_datacite_preserves_required_groups_and_cleans_synonyms(self) -> None:
        groups = [ConceptGroup(terms=["ice: (loss)", "Ice loss", "AND", "sea/ice", "glaciers", "ice caps"])]
        groups.extend(ConceptGroup(terms=[f"term{i}-{j}" for j in range(5)]) for i in range(1, 5))
        groups.append(ConceptGroup(terms=["optional"], required=False))
        view = QueryView(view_id="polar", concept_groups=groups)
        query = query_compiler.compile_query_view("datacite", view).query
        self.assertEqual(query.split(" AND ")[0], '("ice loss" OR "sea ice" OR "glaciers" OR "ice caps")')
        self.assertEqual(query.count(" AND "), 4)
        self.assertEqual(query.count('"'), 24)
        self.assertIn('"term4-0"', query)
        self.assertNotIn("optional", query)

    def test_broad_landscape_plan_may_cover_any_three_landscape_view_types(self) -> None:
        payload = json.loads((ROOT / "tests" / "fixtures" / "llm" / "intent_search_plan.json").read_text(encoding="utf-8"))
        payload["question_type"] = "broad_landscape"
        for types, complete in ((("direct_terminology", "mechanism_method", "application_benchmark"), True),
                                (("direct_terminology", "mechanism_method", "evidence_synthesis"), False)):
            for view, view_type in zip(payload["query_views"], types, strict=True):
                view["view_type"] = view_type
            plan = parse_search_plan(json.dumps(payload), "question")
            self.assertEqual(not plan.coverage_gaps(), complete)

    def test_validation_failure_codes_and_openalex_length_boundary_remain_exact(self) -> None:
        cases = (
            ("openalex", "", "missing query field in JSON response"),
            ("unknown", "query", "unsupported data source: unknown"),
            (
                "openalex",
                '"AI governance" AND (accountability OR',
                "unbalanced quotation marks, parentheses, or trailing Boolean operator",
            ),
            (
                "arxiv",
                "all:test\nall:second",
                "query contains control characters or multiple lines",
            ),
            (
                "openalex",
                "search=query&page=1",
                "query must contain only the source query value, not a URL or API parameter",
            ),
            (
                "crossref",
                "governance AND accountability",
                "crossref relevance search requires plain text, not Boolean operators",
            ),
            (
                "googlescholar",
                "governance AND accountability",
                "googlescholar uses implicit AND with OR groups and minus exclusions",
            ),
            (
                "openalex",
                "governance AND accountability OR transparency",
                "OpenAlex mixed top-level AND/OR requires each OR synonym group to be parenthesized",
            ),
            (
                "openalex",
                "governance*",
                "OpenAlex search= does not accept wildcard syntax; use complete terms",
            ),
            (
                "arxiv",
                "title:governance",
                "arXiv field prefixes must use all:, ti:, abs:, au:, cat:, id:, jr:, co:, or rn:",
            ),
            (
                "pubmed",
                "all:governance",
                "PubMed fields must use bracketed tags such as [Title/Abstract]",
            ),
        )
        for source, query, issue in cases:
            with self.subTest(source=source, issue=issue):
                result = query_compiler.validate_source_query(source, query)
                self.assertFalse(result.ok)
                self.assertEqual(result.issue, issue)

        # Lowercase and/or/not are ordinary words, not operators.
        for source in ("crossref", "googlescholar", "openalex"):
            with self.subTest(source=source):
                self.assertTrue(query_compiler.validate_source_query(source, "research and development or policy").ok)
        self.assertEqual(query_compiler.source_safe_query("openalex", "research and development policy"),
                         "research and development policy")

        long_query = " ".join(f"term{index}" for index in range(600))
        result = query_compiler.validate_source_query("openalex", long_query)
        self.assertFalse(result.ok)
        self.assertEqual(
            result.issue,
            "OpenAlex search query is too long for a safe request URL; use fewer established terms or split the search into query views",
        )

    def test_source_safe_normalization_remains_exact(self) -> None:
        self.assertEqual(
            query_compiler.source_safe_query("semanticscholar", "cross-modal retrieval"),
            "cross modal retrieval",
        )
        self.assertEqual(
            query_compiler.source_safe_query(
                "openalex",
                "search = (AI* AND accountability) AND (AI* AND accountability) filter=x",
            ),
            "(AI AND accountability)",
        )
        self.assertEqual(query_compiler.source_safe_query("arxiv", " all:test "), "all:test")


class ChineseSourceQueryContract(unittest.TestCase):
    def test_chinese_databases_are_planned_and_queried_in_chinese(self) -> None:
        plan_json = json.dumps({
            "intent": "查找数字治理赋能乡村振兴的文献。", "question_type": "specific_relation",
            "core_concepts": ["数字治理", "乡村振兴"], "must_have_facets": ["数字治理", "乡村振兴"],
            "query_views": [{"view_id": "direct", "view_type": "direct_terminology", "purpose": "直接术语",
                             "concept_groups": [
                                 {"label": "治理", "terms": ["数字治理", "数字化治理"], "required": True, "field_hint": "title"},
                                 {"label": "乡村", "terms": ["乡村振兴", "农村振兴"], "required": True, "field_hint": "all"}],
                             "exclusions": []}],
        }, ensure_ascii=False)
        llm = FixtureLLM(plan_json, '{"query": "(数字治理 OR 数字化治理) AND 乡村振兴", "rationale": "核心概念"}')
        planner = QueryPlanner(llm)
        plan = asyncio.run(planner.plan("数字治理如何赋能乡村振兴？", portfolio_required=False, language="zh"))
        proposal = asyncio.run(planner.propose("nssd", "数字治理如何赋能乡村振兴？", plan, operation="generate"))
        self.assertEqual(proposal.query, "(数字治理 OR 数字化治理) AND 乡村振兴")
        self.assertEqual(llm.calls[0]["messages"][0]["content"], SYSTEM_SEARCH_INTENT_ANALYSIS_ZH)
        self.assertIn("国家哲学社会科学文献中心", llm.calls[1]["messages"][0]["content"])
        self.assertIn("研究问题：", llm.calls[1]["messages"][1]["content"])

        view = plan.query_views[0]
        self.assertEqual({source: query_compiler.compile_query_view(source, view).query for source in ("wanfang", "nssd", "yiigle")}, {
            "wanfang": "标题:(数字治理 OR 数字化治理) AND (乡村振兴 OR 农村振兴)",
            "nssd": "(数字治理 OR 数字化治理) AND (乡村振兴 OR 农村振兴)",
            "yiigle": "数字治理 乡村振兴",
        })
        self.assertFalse(query_compiler.validate_source_query("wanfang", "digital governance").ok)
        self.assertFalse(query_compiler.validate_source_query("yiigle", "糖尿病 OR 消渴").ok)
        self.assertFalse(query_compiler.validate_source_query("nssd", 'IKTE="乡村振兴"').ok)

