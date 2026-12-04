import json
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import SandboxCase  # noqa: E402
import gate4_data  # noqa: E402


class ExampleIsClean(SandboxCase):
    def test_all_four_gates_pass_with_no_findings(self):
        for rep in (self.g1(), self.g2(), self.g3(), self.g4()):
            self.assertEqual(rep.status, "PASSED", rep.text())
            self.assertEqual(rep.findings, [], rep.text())


class Gate1(SandboxCase):
    def test_missing_actors(self):
        self.edit_regex("brd.md", r"## Actors.*?## Permissions", "## Permissions")
        self.assertRejects(self.g1(), "G1-01")

    def test_missing_rbac_table(self):
        self.edit_regex("brd.md", r"\| Role \|.*?\n\n", "\n")
        self.assertRejects(self.g1(), "G1-02")

    def test_missing_p99(self):
        self.edit("brd.md", "and p99 < 500 ms ", "")
        self.assertRejects(self.g1(), "G1-03")

    def test_missing_throughput(self):
        self.edit("brd.md", "300 RPS at peak", "high load at peak")
        self.assertRejects(self.g1(), "G1-04")

    def test_missing_availability(self):
        self.edit("brd.md", "99.9%", "high")
        self.assertRejects(self.g1(), "G1-05")

    def test_rto_without_number(self):
        self.edit("brd.md", "RTO < 1 hour", "RTO as soon as possible")
        self.assertRejects(self.g1(), "G1-06")

    def test_failure_section_needs_idempotency(self):
        self.edit("brd.md", "Idempotency", "Deduplication")
        self.assertRejects(self.g1(), "G1-07")

    def test_story_without_then(self):
        self.edit("brd.md", "- Then the listing is saved and appears in search within 5 seconds", "- And nothing else")
        self.assertRejects(self.g1(), "G1-08")

    def test_story_without_so_that(self):
        self.edit("brd.md", ", so that buyers can find it.", ".")
        self.assertRejects(self.g1(), "G1-08")

    def test_arabic_vague_words_rejected(self):
        original = self.read("brd.md")
        for line in ("النظام يجب أن يكون سريع وآمن.", "واجهة سهلة الاستخدام للعملاء.", "منصة قابلة للتوسع."):
            self.write("brd.md", original)
            self.edit("brd.md", "## Tenancy\n", line + "\n\n## Tenancy\n")
            self.assertRejects(self.g1(), "G1-09")

    def test_arabic_line_with_arabic_indic_digits_passes(self):
        self.edit("brd.md", "## Tenancy\n", "الدفع سريع: أقل من ٤٠٠ مللي ثانية.\n\n## Tenancy\n")
        self.assertNotIn("G1-09", self.ids(self.g1()))

    def test_arabic_time_units_make_vague_line_measurable(self):
        original = self.read("brd.md")
        for unit in ("ملي ثانية", "مللي ثانية", "ميلي ثانية", "ميللي ثانية", "ثوان", "ثواني", "ثانية",
                     "دقيقة", "دقائق", "ساعة", "ساعات", "يوم", "أيام", "ايام"):
            with self.subTest(unit=unit):
                self.write("brd.md", original)
                self.edit("brd.md", "## Tenancy\n", f"الدفع سريع: ٤٠٠ {unit}.\n\n## Tenancy\n")
                self.assertNotIn("G1-09", self.ids(self.g1()))

    def test_arabic_comparator_makes_vague_line_measurable_without_unit(self):
        self.edit("brd.md", "## Tenancy\n", "النظام قابل للتوسع: أكثر من ٤٠٠.\n\n## Tenancy\n")
        self.assertNotIn("G1-09", self.ids(self.g1()))

    def test_port_number_does_not_make_vague_line_measurable(self):
        self.edit("brd.md", "## Tenancy\n", "The connection is secure on port 443.\n\n## Tenancy\n")
        self.assertRejects(self.g1(), "G1-09")

    def test_arabic_indic_digits_inside_identifier_are_not_a_metric(self):
        self.edit("brd.md", "## Tenancy\n", "الدفع سريع في الإصدارv٤٠٠ مللي ثانية.\n\n## Tenancy\n")
        self.assertRejects(self.g1(), "G1-09")

    def test_arabic_words_that_merely_contain_the_root_are_not_flagged(self):
        self.edit("brd.md", "## Tenancy\n", "الأمن السيبراني مسؤولية فريق المنصة.\n\n## Tenancy\n")
        self.assertNotIn("G1-09", self.ids(self.g1()))

    def test_vague_word_rejected_but_number_or_marker_allows_it(self):
        self.edit("brd.md", "## Tenancy", "The checkout must be fast.\n\n## Tenancy")
        rep = self.g1()
        self.assertRejects(rep, "G1-09")
        self.edit("brd.md", "The checkout must be fast.", "The checkout must be fast: p95 < 400 ms.")
        self.assertNotIn("G1-09", self.ids(self.g1()))
        self.edit("brd.md", "The checkout must be fast: p95 < 400 ms.", "Marketing copy says fast. <!-- vague-ok -->")
        self.assertNotIn("G1-09", self.ids(self.g1()))

    def test_missing_tenancy_and_regulation(self):
        self.edit_regex("brd.md", r"## Tenancy.*?## Data hosting and regulation.*?## Failure", "## Failure")
        ids = self.ids(self.g1())
        self.assertIn("G1-10", ids)
        self.assertIn("G1-11", ids)

    def test_segregation_of_duties_is_a_warning_only(self):
        self.edit("brd.md", "Segregation of duties: the person who requests a refund cannot approve it (maker-checker, four-eyes).", "")
        self.edit("brd.md", "so that no one approves their own request", "so that refunds are checked")
        self.edit("brd.md", "approve a refund requested by someone else", "approve a refund")
        rep = self.g1()
        self.assertIn("G1-12", self.ids(rep, "warn"))
        self.assertNotIn("G1-12", self.ids(rep, "error"))


class Gate2(SandboxCase):
    def mutate(self, fn):
        data = json.loads(self.read("contexts.json"))
        fn(data)
        self.write("contexts.json", json.dumps(data))

    def test_no_core_context(self):
        self.mutate(lambda d: [c.update(classification="supporting") for c in d["contexts"]])
        self.assertRejects(self.g2(), "G2-01")

    def test_aggregate_root_in_two_contexts(self):
        self.mutate(lambda d: d["contexts"][1]["aggregate_roots"].append("Listing"))
        self.assertRejects(self.g2(), "G2-02")

    def test_shared_table(self):
        self.mutate(lambda d: d["contexts"][1]["tables"].append("listings"))
        self.assertRejects(self.g2(), "G2-03")

    def test_shared_database_mechanism_and_unknown_context(self):
        self.mutate(lambda d: d["relationships"][1].update(mechanism="shared-db"))
        self.assertRejects(self.g2(), "G2-04")
        self.mutate(lambda d: d["relationships"][1].update(mechanism="rest", upstream="Nowhere"))
        self.assertRejects(self.g2(), "G2-04")

    def test_event_without_outbox(self):
        self.mutate(lambda d: d["relationships"][2].pop("outbox"))
        self.assertRejects(self.g2(), "G2-05")

    def test_external_system_without_acl(self):
        self.mutate(lambda d: d["external_systems"][0].update(acl=False))
        self.assertRejects(self.g2(), "G2-06")

    def test_external_relationship_must_use_acl_pattern(self):
        self.mutate(lambda d: d["relationships"][0].update(pattern="conformist"))
        self.assertRejects(self.g2(), "G2-06")

    def test_shared_kernel_needs_justification_and_pattern_valid(self):
        self.mutate(lambda d: d["relationships"][1].update(pattern="shared-kernel"))
        self.assertRejects(self.g2(), "G2-07")
        self.mutate(lambda d: d["relationships"][1].update(pattern="magic"))
        self.assertRejects(self.g2(), "G2-07")

    def test_ledger_fed_by_unsigned_or_direct_calls(self):
        self.mutate(lambda d: d["relationships"][3].update(signed=False))
        self.assertRejects(self.g2(), "G2-08")
        self.mutate(lambda d: d["relationships"][3].update(signed=True, mechanism="rest"))
        self.assertRejects(self.g2(), "G2-08")

    def test_glossary_errors(self):
        self.mutate(lambda d: d["glossary"].update(Order={"Orders": "short"}))
        self.assertRejects(self.g2(), "G2-09")
        self.mutate(lambda d: d["glossary"].update(Order={"Ghost": "A long enough definition."}))
        self.assertRejects(self.g2(), "G2-09")

    def test_cycle_is_a_warning(self):
        self.mutate(lambda d: d["relationships"].append(
            {"upstream": "Orders", "downstream": "Catalog", "pattern": "customer-supplier", "mechanism": "rest"}))
        rep = self.g2()
        self.assertIn("G2-10", self.ids(rep, "warn"))
        self.assertEqual(rep.status, "PASSED")


class Gate3(SandboxCase):
    ADR = "adr/0001-use-postgresql-as-the-primary-database.md"

    def test_adr_missing_status_date_and_sections(self):
        self.edit(self.ADR, "- Status: accepted\n", "")
        self.edit(self.ADR, "- Date: 2026-11-13", "- Date: 2026-13-45")
        self.edit(self.ADR, "## Decision Outcome", "## Outcome")
        rep = self.g3()
        self.assertRejects(rep, "G3-01")
        self.assertGreaterEqual(len([f for f in rep.errors if f["id"] == "G3-01"]), 3)

    def test_single_option(self):
        self.edit(self.ADR, "- MySQL 8\n- MongoDB 7\n", "")
        self.assertRejects(self.g3(), "G3-02")

    def test_no_negative_consequences(self):
        self.edit(self.ADR, "### Negative Consequences", "### Notes")
        self.edit_regex(self.ADR, r"- Bad, because[^\n]*\n", "")
        self.assertRejects(self.g3(), "G3-03")

    def test_placeholder_left_in_template(self):
        self.edit(self.ADR, "# Use PostgreSQL as the primary database", "# [short title of solved problem and decision]")
        self.assertRejects(self.g3(), "G3-04")

    def test_missing_adr_topics_is_a_warning(self):
        os.remove(self.path("adr/0003-authenticate-with-oidc.md"))
        rep = self.g3()
        self.assertIn("G3-05", self.ids(rep, "warn"))
        self.assertEqual(rep.status, "PASSED")

    def test_missing_level_3(self):
        self.edit_regex("c4.md", r"## Level 3.*", "")
        self.assertRejects(self.g3(), "G3-06")

    def test_undeclared_element_and_syntax_errors(self):
        self.edit("c4.md", 'Rel(web, api, "Calls", "JSON / HTTPS")', 'Rel(web, ghost, "Calls", "JSON / HTTPS")')
        self.assertRejects(self.g3(), "G3-07")
        self.edit("c4.md", 'Rel(buyer, web, "Uses", "HTTPS")', 'Rel(buyer, web, "Uses", "HTTPS"')
        self.assertRejects(self.g3(), "G3-07")

    def test_duplicate_id_and_unknown_line(self):
        self.edit("c4.md", 'Person(seller, "Seller", "Lists books for a shop")', 'Person(buyer, "Seller", "dup")')
        self.assertRejects(self.g3(), "G3-07")
        self.edit("c4.md", "C4Context\n", "C4Context\n  Banana(x)\n")
        self.assertRejects(self.g3(), "G3-07")

    def test_relationship_without_protocol(self):
        self.edit("c4.md", 'Rel(web, api, "Calls", "JSON / HTTPS")', 'Rel(web, api, "Calls")')
        self.assertRejects(self.g3(), "G3-08")

    def test_container_without_technology(self):
        self.edit("c4.md", 'Container(web, "Web App", "Next.js 15", "Storefront and seller portal")', 'Container(web, "Web App")')
        self.assertRejects(self.g3(), "G3-09")

    def test_spof_error_then_waiver(self):
        self.edit("c4.md", "Tenant data and ledger, primary with a streaming replica and automatic failover", "Tenant data and ledger")
        self.assertRejects(self.g3(), "G3-10")
        self.edit("c4.md", "Rel(buyer, web", "%% spof-accepted: db - single node accepted for the pilot until 2027-01\n  Rel(buyer, web")
        self.assertNotIn("G3-10", self.ids(self.g3()))

    def test_waiver_without_reason_does_not_count(self):
        self.edit("c4.md", "Tenant data and ledger, primary with a streaming replica and automatic failover", "Tenant data and ledger")
        self.edit("c4.md", "Rel(buyer, web", "%% spof-accepted: db\n  Rel(buyer, web")
        self.assertRejects(self.g3(), "G3-10")

    def test_dead_letter_queue_required(self):
        for rel in ("c4.md", "adr/0004-publish-events-through-a-transactional-outbox.md"):
            text = self.read(rel)
            text = re.sub(r"dead[- ]letter queue|\bDLQ\b|Dead-letter handling", "poison bin", text, flags=re.I)
            self.write(rel, text)
        self.assertRejects(self.g3(), "G3-11")

    def test_orphan_element_warns(self):
        self.edit("c4.md", 'Person(seller, "Seller", "Lists books for a shop")', 'Person(seller, "Seller", "Lists books for a shop")\n  Person(lonely, "Lonely", "No links")')
        self.assertIn("G3-12", self.ids(self.g3(), "warn"))


class Gate4Sql(SandboxCase):
    def test_float_money(self):
        self.edit("schema.sql", "amount NUMERIC(18,4)", "amount DOUBLE PRECISION")
        self.assertRejects(self.g4(), "G4-01")

    def test_money_type_rejected(self):
        self.edit("schema.sql", "amount NUMERIC(18,4)", "amount MONEY")
        self.assertRejects(self.g4(), "G4-01")

    def test_decimal_scale_and_integer_naming(self):
        self.edit("schema.sql", "amount NUMERIC(18,4)", "amount NUMERIC(18,0)")
        self.assertRejects(self.g4(), "G4-02")
        self.edit("schema.sql", "amount NUMERIC(18,0)", "amount NUMERIC")
        self.assertRejects(self.g4(), "G4-02")
        self.edit("schema.sql", "total_minor BIGINT", "total BIGINT")
        self.assertIn("G4-02", self.ids(self.g4(), "warn"))

    def test_tenant_id_missing_unindexed_or_without_rls(self):
        self.edit_regex("schema.sql", r"(CREATE TABLE outbox_events \(\s+id UUID PRIMARY KEY,\s+)tenant_id[^\n]*\n\s+", r"\1")
        self.assertRejects(self.g4(), "G4-03")

    def test_tenant_index_must_lead_with_tenant(self):
        self.edit("schema.sql", "CREATE INDEX listings_tenant_idx ON listings (tenant_id);", "CREATE INDEX listings_tenant_idx ON listings (title, tenant_id);")
        self.assertRejects(self.g4(), "G4-03")

    def test_rls_not_enabled_and_policy_missing(self):
        self.edit("schema.sql", "ALTER TABLE listings ENABLE ROW LEVEL SECURITY;", "")
        self.assertRejects(self.g4(), "G4-03")

    def test_policy_missing(self):
        self.edit_regex("schema.sql", r"CREATE POLICY orders_tenant_isolation[^\n]*\n", "")
        self.assertRejects(self.g4(), "G4-03")

    def test_tenant_id_nullable(self):
        self.edit("schema.sql", "tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,\n  event_type", "tenant_id UUID REFERENCES tenants(id) ON DELETE RESTRICT,\n  event_type")
        self.assertRejects(self.g4(), "G4-03")

    def test_shared_tables_exemption_and_other_tenancy_modes(self):
        self.edit("schema.sql", "CREATE TABLE tenants (", "CREATE TABLE currencies (\n  code CHAR(3) PRIMARY KEY\n);\nCREATE TABLE tenants (")
        self.assertRejects(self.g4(), "G4-03")
        self.assertNotIn("G4-03", self.ids(self.g4(shared_tables=["currencies"])))
        rep = self.g4(tenancy="schema")
        self.assertNotIn("G4-03", self.ids(rep, "error"))
        self.assertIn("G4-03", self.ids(rep, "warn"))

    def test_ledger_not_append_only(self):
        self.edit_regex("schema.sql", r"CREATE TRIGGER journal_entries_no_mutation.*?forbid_ledger_mutation\(\);", "")
        self.assertRejects(self.g4(), "G4-04")

    def test_noop_trigger_function_does_not_count(self):
        self.edit("schema.sql", "RAISE EXCEPTION 'ledger rows are append-only';", "RETURN NEW;")
        self.assertRejects(self.g4(), "G4-04")

    def test_revoke_also_counts(self):
        self.edit_regex("schema.sql", r"CREATE TRIGGER journal_entries_no_mutation.*?forbid_ledger_mutation\(\);", "REVOKE UPDATE, DELETE ON journal_entries FROM PUBLIC;")
        self.assertEqual([f for f in self.g4().errors if f["where"] == "journal_entries" and f["id"] == "G4-04"], [])

    def test_ledger_cascade_delete(self):
        self.edit("schema.sql", "entry_id UUID NOT NULL REFERENCES journal_entries(id) ON DELETE RESTRICT", "entry_id UUID NOT NULL REFERENCES journal_entries(id) ON DELETE CASCADE")
        self.assertRejects(self.g4(), "G4-04")

    def test_balance_trigger_missing(self):
        self.edit_regex("schema.sql", r"CREATE CONSTRAINT TRIGGER.*?check_entry_balanced\(\);", "")
        self.assertRejects(self.g4(), "G4-05")

    def test_balance_trigger_must_be_deferrable(self):
        self.edit("schema.sql", "DEFERRABLE INITIALLY DEFERRED ", "")
        self.assertRejects(self.g4(), "G4-05")

    def test_status_without_check(self):
        self.edit("schema.sql", "status TEXT NOT NULL CHECK (status IN ('pending','paid','cancelled','refunded'))", "status TEXT NOT NULL")
        self.assertRejects(self.g4(), "G4-06")

    def test_ledger_audit_columns(self):
        self.edit("schema.sql", "  content_hash TEXT NOT NULL,\n", "", 1)
        self.assertRejects(self.g4(), "G4-07")

    def test_primary_key_required(self):
        self.edit("schema.sql", "id UUID PRIMARY KEY,\n  tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,\n  event_type", "id UUID,\n  tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE RESTRICT,\n  event_type")
        self.assertRejects(self.g4(), "G4-08")

    def test_snake_case(self):
        self.edit("schema.sql", "event_type TEXT NOT NULL", "eventType TEXT NOT NULL")
        self.assertRejects(self.g4(), "G4-09")

    def test_foreign_key_to_later_table(self):
        self.edit("schema.sql", "  name TEXT NOT NULL,", "  name TEXT NOT NULL,\n  last_order UUID REFERENCES orders(id),", 1)
        self.assertRejects(self.g4(), "G4-10")

    def test_fk_without_index_warns(self):
        self.edit("schema.sql", "CREATE INDEX orders_buyer_id_idx ON orders (buyer_id);", "")
        self.assertIn("G4-12", self.ids(self.g4(), "warn"))


class Gate4ErdAndBacklog(SandboxCase):
    def test_erd_entity_without_table(self):
        self.edit("erd.md", "  tenants ||--o{ accounts : has", "  tenants ||--o{ accounts : has\n  tenants ||--o{ ghosts : has")
        self.assertRejects(self.g4(), "G4-11")

    def test_erd_syntax_error(self):
        self.edit("erd.md", "  tenants ||--o{ accounts : has", "  tenants -> accounts")
        self.assertRejects(self.g4(), "G4-11")

    def test_erd_missing_table_warns(self):
        self.edit_regex("erd.md", r"  tenants \|\|--o\{ outbox_events : emits\n", "")
        self.assertIn("G4-11", self.ids(self.g4(), "warn"))

    def mutate_backlog(self, fn):
        data = json.loads(self.read("backlog.json"))
        fn(data)
        self.write("backlog.json", json.dumps(data))

    def test_backlog_cycle(self):
        self.mutate_backlog(lambda d: d["tasks"][0].update(depends_on=["T11"]))
        self.assertRejects(self.g4(), "G4-13")

    def test_backlog_unknown_dependency_and_duplicate_id(self):
        self.mutate_backlog(lambda d: d["tasks"][1].update(depends_on=["T99"]))
        self.assertRejects(self.g4(), "G4-13")
        self.mutate_backlog(lambda d: d["tasks"][1].update(depends_on=["T1"], id="T1"))
        self.assertRejects(self.g4(), "G4-13")

    def test_backlog_layer_order(self):
        self.mutate_backlog(lambda d: d["tasks"][3].update(depends_on=["T9"]))
        self.assertRejects(self.g4(), "G4-14")

    def test_backlog_needs_test_tasks(self):
        self.mutate_backlog(lambda d: d.update(tasks=[t for t in d["tasks"] if t["layer"] != "test"]))
        self.assertRejects(self.g4(), "G4-15")

    def test_backlog_order_is_topological(self):
        order = gate4_data.backlog_order(self.path("backlog.json"))
        pos = {t: i for i, t in enumerate(order)}
        data = json.loads(self.read("backlog.json"))
        for t in data["tasks"]:
            for d in t["depends_on"]:
                self.assertLess(pos[d], pos[t["id"]])


class SqlParser(unittest.TestCase):
    def test_comments_and_semicolons_in_function_bodies(self):
        sql = """
        -- CREATE TABLE fake (id int);
        /* CREATE TABLE fake2 (id int); */
        CREATE TABLE real_one (id UUID PRIMARY KEY, note TEXT DEFAULT 'a;b');
        CREATE FUNCTION f() RETURNS trigger AS $body$
        BEGIN
          RAISE EXCEPTION 'x; y';
        END;
        $body$ LANGUAGE plpgsql;
        """
        m = gate4_data.parse_sql(sql)
        self.assertEqual(list(m["tables"]), ["real_one"])
        self.assertIn("f", m["functions"])
        self.assertIn("RAISE EXCEPTION", m["functions"]["f"])

    def test_schema_qualified_and_quoted_names(self):
        m = gate4_data.parse_sql('CREATE TABLE public."Orders" (id UUID PRIMARY KEY);')
        self.assertIn("orders", m["tables"])
        self.assertEqual(m["tables"]["orders"]["raw"], "Orders")


if __name__ == "__main__":
    unittest.main()
