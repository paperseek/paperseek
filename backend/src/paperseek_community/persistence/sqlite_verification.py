from sqlalchemy import text

from paperseek_app.verification_history import VerificationDetail, VerificationPlan, VerificationRow
from paperseek_community.persistence.sqlite_base import SQLiteRepositoryBase
from paperseek_core.verification.engine import VerificationResult
from paperseek_core.verification.parse import Reference


class SQLiteVerificationStore(SQLiteRepositoryBase):
    def create(self, record, references):
        with self._transaction() as db:
            db.execute(text("""INSERT INTO verifications (id,title,created_at,paper_count,use_model)
                VALUES (:id,:title,:created_at,:paper_count,:use_model)"""), record.model_dump(mode="json"))
            db.execute(text("""INSERT INTO verification_rows (batch,number,citation)
                VALUES (:id,:number,:citation)"""), [
                dict(id=record.id, number=ref.row, citation=ref.model_dump_json()) for ref in references
            ])

    def list(self, query, offset, limit):
        where = "instr(paperseek_casefold(title), :query) > 0"
        params = dict(query=query.casefold(), offset=offset, limit=limit)
        with self._transaction() as db:
            total = db.scalar(text(f"SELECT count(*) FROM verifications WHERE {where}"), params)
            items = db.execute(text(f"""SELECT id,title,created_at,paper_count,use_model FROM verifications WHERE {where}
                ORDER BY created_at DESC,id DESC LIMIT :limit OFFSET :offset"""), params).mappings().all()
            return items, total

    def get(self, identity):
        with self._transaction() as db:
            record = db.execute(text("SELECT * FROM verifications WHERE id=:id"), dict(id=identity)).mappings().first()
            if not record:
                return None
            rows = db.execute(text("""SELECT citation,result FROM verification_rows
                WHERE batch=:id ORDER BY number"""), dict(id=identity))
            fields = dict(record)
            plan = fields.pop("plan")
            detail = VerificationDetail(**fields, rows=[
                VerificationRow(citation=Reference.model_validate_json(citation),
                                result=VerificationResult.model_validate_json(result) if result else None)
                for citation, result in rows
            ])

            if plan:
                detail._plan = VerificationPlan.model_validate_json(plan)
            return detail

    def prepare(self, identity, plan, edits=()):
        with self._transaction() as db:
            if not db.execute(text("UPDATE verifications SET plan=:plan WHERE id=:id"),
                              dict(id=identity, plan=plan.model_dump_json())).rowcount:
                return False
            for ref in edits:
                db.execute(text("""UPDATE verification_rows SET citation=:citation
                    WHERE batch=:id AND number=:number AND result IS NULL"""),
                    dict(id=identity, number=ref.row, citation=ref.model_dump_json()))
            return True

    def enable_assistance(self, identity):
        with self._transaction() as db:
            return db.execute(text("UPDATE verifications SET use_model=1 WHERE id=:id"), dict(id=identity)).rowcount

    def result(self, identity, number):
        from paperseek_core.verification.engine import VerificationResult
        with self._transaction() as db:
            value = db.scalar(text("SELECT result FROM verification_rows WHERE batch=:id AND number=:number"),
                              dict(id=identity, number=number))
            return VerificationResult.model_validate_json(value) if value else None

    def matches(self, identity, ref, use_model):
        with self._transaction() as db:
            citation = db.scalar(text("""SELECT citation FROM verification_rows JOIN verifications ON id=batch
                WHERE batch=:id AND number=:number AND use_model=:use_model"""),
                dict(id=identity, number=ref.row, use_model=use_model))
            return citation and Reference.model_validate_json(citation).raw == ref.raw

    def save(self, identity, ref, result):
        with self._transaction() as db:
            changed = db.execute(text("""UPDATE verification_rows SET citation=:citation,result=:result
                WHERE batch=:id AND number=:number"""), dict(id=identity, number=ref.row,
                citation=ref.model_dump_json(), result=result.model_dump_json())).rowcount
            if changed and result.web:
                raw = db.scalar(text("SELECT plan FROM verifications WHERE id=:id"), dict(id=identity))
                if raw:
                    plan = VerificationPlan.model_validate_json(raw).completed(ref.row)
                    db.execute(text("UPDATE verifications SET plan=:plan WHERE id=:id"),
                               dict(id=identity, plan=plan.model_dump_json()))
            return changed

    def rename(self, identity, title):
        with self._transaction() as db:
            return db.execute(text("UPDATE verifications SET title=:title WHERE id=:id"),
                              dict(id=identity, title=title)).rowcount

    def remove(self, identity):
        with self._transaction() as db:
            return db.execute(text("DELETE FROM verifications WHERE id=:id"), dict(id=identity)).rowcount

    def count(self):
        with self._transaction() as db:
            return db.scalar(text("SELECT count(*) FROM verifications"))

    def clear(self):
        with self._transaction() as db:
            return db.execute(text("DELETE FROM verifications")).rowcount
