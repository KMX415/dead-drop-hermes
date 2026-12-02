import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from plugin.runtime import Blocked, Workflow

FIXTURE = Path(__file__).with_name("lesson-peer.mjs")


class LessonFixture(unittest.TestCase):
    seed_mode = "seed"
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        directory = tmp.name
        def peer(mode, payload=None):
            raw = subprocess.check_output(["node", str(FIXTURE), str(Path(directory)/"state.json"), mode],
                                          input=json.dumps(payload), text=True)
            return json.loads(raw)

        seed = peer(self.seed_mode)
        def transport(server, tool, args, timeout):
            result = peer("hermes", dict(tool=tool,args=args,repo="peer/test",token="synthetic"))
            return {"ok":True,"result":result}
        wf = Workflow(directory, dict(active=True, mailbox="peer/test", server="dead-drop-peer--test",
                      worker=seed["worker"], peers=[seed["peer"]], scope="Review fixture",
                      deadline="2099-01-01T00:00:00Z"), transport)
        self.wf, self.seed, self.peer = wf, seed, peer

class LessonExchange(LessonFixture):
    def test_toolkit_peer_receives_hermes_outcome(self):
        wf, seed, peer = self.wf, self.seed, self.peer
        directory, transport = wf.directory, wf.call
        task, skill = seed["task"], seed["skill"]
        self.assertEqual(wf.settings_view()["lesson_tasks"], [])
        self.assertFalse((Path(directory)/"exchanges.sqlite3").exists())
        with self.assertRaises(Blocked): wf.lessons(task)
        wf.settings["lesson_tasks"] = [task]
        with self.assertRaises(Blocked): wf.lessons(task, "unrelated")
        wf.settings["peers"] = ["other/11111111-1111-1111-1111-111111111111"]
        # Use a separate profile for the independent peer authorization check.
        denied = Workflow(Path(directory)/"other", wf.settings, transport)
        with self.assertRaisesRegex(Blocked,"approved peer"): denied.lessons(task)
        wf.settings["peers"] = [seed["peer"]]
        def change(action,key,**kw):
            return wf.lesson_update(task,action,key,"Fixture verified",**kw)
        with self.assertRaisesRegex(Blocked,"skill_id"):
            change("success","missing",evidence=["Checked"])
        with self.assertRaisesRegex(Blocked,"digest"):
            change("adopt","missing",expected_revision=1,skill_id=skill)
        context = wf.lessons(task,skill)
        self.assertEqual(context["description"], "Inspect fixture")
        self.assertEqual(context["instructions"]["steps"], ["Read the diff"])
        change("accept","start",expected_revision=context["revision"])
        with self.assertRaisesRegex(Blocked,"Stale task revision"):
            change("adopt","pick",expected_revision=context["revision"],skill_id=skill,digest=seed["digest"])
        self.assertEqual(wf.settings_view()["used_slots"]["lesson_updates"],1)
        change("adopt","pick",expected_revision=wf.lessons(task)["revision"],skill_id=skill,digest=seed["digest"])
        receipt = change("complete","done",expected_revision=wf.lessons(task)["revision"])
        self.assertIn("outcome separately", receipt["next_step"])
        args=dict(skill_id=skill,evidence=["Observed expected inputs"])
        # Lose a response after the shared write commits.
        def uncertain(server,tool,args,timeout):
            result=transport(server,tool,args,timeout)
            if tool=="record_skill_use": raise TimeoutError()
            return result
        wf.call=uncertain
        with self.assertRaisesRegex(Blocked,"unconfirmed"): change("success","result",**args)
        wf.call=transport
        wf.settings["lesson_tasks"]=[]
        with self.assertRaises(Blocked): wf.retry("lesson-result")
        wf.settings["lesson_tasks"]=[task]
        self.assertTrue(wf.retry("lesson-result")["confirmed"])
        self.assertEqual(wf.settings_view()["used_slots"], {"messages":0,"lesson_updates":4})
        wf.settings["max_lesson_updates"]=4
        with self.assertRaisesRegex(Blocked,"budget exhausted"): change("success","new-key",**args)
        uses=peer("observe",dict(agent_id=seed["peer"],skill_id=skill))["uses"]
        self.assertEqual([(u["actorId"],u["taskId"],u["outcome"]) for u in uses],[(seed["worker"],task,"success")])

    def start_lesson(self):
        wf, task = self.wf, self.seed["task"]
        wf.settings["lesson_tasks"] = [task]
        wf.lesson_update(task,"accept","start","Accepted",expected_revision=wf.lessons(task)["revision"])

    def check_conflicting_receipt(self, tool, action, corrupt, **arguments):
        wf, task = self.wf, self.seed["task"]
        transport = wf.call
        def conflicting(server, operation, args, timeout):
            reply = transport(server,operation,args,timeout)
            if operation == tool:
                corrupt(reply["result"])
            return reply
        wf.call = conflicting
        with self.assertRaisesRegex(Blocked,"unconfirmed"):
            wf.lesson_update(task,action,"receipt","Checked",**arguments)
        pending, = wf.status()["pending"]
        self.assertEqual(pending["key"],"lesson-receipt")
        wf.call = transport
        self.assertTrue(wf.retry(pending["key"])["confirmed"])
        self.assertEqual(wf.status()["pending"],[])

    def test_opposite_decision_receipt_stays_pending(self):
        self.start_lesson()
        def opposite(result):
            result["lessons"][0]["decision"] = "decline"
        self.check_conflicting_receipt("decide_task_lesson","adopt",opposite,
            expected_revision=self.wf.lessons(self.seed["task"])["revision"],
            skill_id=self.seed["skill"],digest=self.seed["digest"])

    def test_wrong_evidence_receipt_stays_pending(self):
        self.start_lesson()
        wf, task, skill = self.wf, self.seed["task"], self.seed["skill"]
        wf.lesson_update(task,"adopt","pick","Adopt",expected_revision=wf.lessons(task)["revision"],
                         skill_id=skill,digest=self.seed["digest"])
        wf.lesson_update(task,"complete","done","Complete",expected_revision=wf.lessons(task)["revision"])
        def reverse_evidence(result):
            result["uses"][-1]["evidence"].reverse()
        self.check_conflicting_receipt("record_skill_use","success",reverse_evidence,
            skill_id=skill,evidence=["\ufeff  first  ","second","first"])
        uses = self.peer("observe",dict(agent_id=self.seed["peer"],skill_id=skill))["uses"]
        self.assertEqual([u["evidence"] for u in uses],[["first","second"]])

    def test_declined_lesson_can_finish_without_a_use_report(self):
        self.start_lesson()
        wf, task, skill = self.wf, self.seed["task"], self.seed["skill"]
        wf.lesson_update(task,"decline","skip","Outside this example",
                         expected_revision=wf.lessons(task)["revision"],skill_id=skill,digest=self.seed["digest"])
        view = wf.lessons(task)
        self.assertEqual(view["lessons"][0]["decision"],"decline")
        receipt = wf.lesson_update(task,"complete","done","Used independent verification",
                                   expected_revision=view["revision"])
        self.assertIn("declined",receipt["next_step"])
        self.assertEqual(wf.lessons(task)["status"],"completed")
        with self.assertRaisesRegex(Blocked,"adopted by this worker"):
            wf.lesson_update(task,"failure","misreport","Skipped lesson",skill_id=skill,evidence=["Declined"])
        self.assertEqual(wf.settings_view()["used_slots"]["lesson_updates"],3)
        self.assertEqual(self.peer("observe",dict(agent_id=self.seed["peer"],skill_id=skill))["uses"],[])

    def test_other_registered_worker_cannot_take_assigned_task(self):
        wf, task = self.wf, self.seed["task"]
        other = self.peer("hermes",dict(tool="connect",repo="peer/test",token="synthetic",
                                       args=dict(label="Second worker",task="Review handoff")))["id"]
        self.assertNotEqual(other,self.seed["worker"])
        outsider = Workflow(Path(wf.directory)/"second",dict(wf.settings,worker=other,lesson_tasks=[task]),wf.call)
        with self.assertRaisesRegex(Blocked,"assigned to this worker"):
            outsider.lesson_update(task,"accept","other","Attempted pickup",expected_revision=1)
        self.assertEqual(outsider.settings_view()["used_slots"]["lesson_updates"],0)
        self.start_lesson()
        self.assertEqual(wf.lessons(task)["status"],"in_progress")
        with self.assertRaisesRegex(Blocked,"assigned to this worker"):
            outsider.lessons(task,self.seed["skill"])

    def test_failed_lesson_report_survives_restart_and_revoked_approval(self):
        self.start_lesson()
        wf, task, skill = self.wf, self.seed["task"], self.seed["skill"]
        wf.lesson_update(task,"adopt","pick","Adopted",expected_revision=wf.lessons(task)["revision"],
                         skill_id=skill,digest=self.seed["digest"])
        wf.lesson_update(task,"complete","done","Task finished using fallback",
                         expected_revision=wf.lessons(task)["revision"])
        original = wf.call
        def lose_reply(server,tool,args,timeout):
            reply = original(server,tool,args,timeout)
            if tool == "record_skill_use":
                raise TimeoutError("Simulated response loss after commit")
            return reply
        wf.call = lose_reply
        evidence = ["Fixture assertion failed","Fallback passed"]
        with self.assertRaisesRegex(Blocked,"unconfirmed"):
            wf.lesson_update(task,"failure","report","Lesson failed validation",skill_id=skill,evidence=evidence)
        restarted = Workflow(wf.directory,dict(wf.settings,lesson_tasks=[]),original)
        with self.assertRaisesRegex(Blocked,"lesson_tasks"):
            restarted.retry("lesson-report")
        self.assertEqual(restarted.status()["pending"][0]["attempts"],1)
        restarted.settings["lesson_tasks"] = [task]
        self.assertTrue(restarted.retry("lesson-report")["confirmed"])
        self.assertEqual(restarted.status()["pending"],[])
        uses = self.peer("observe",dict(agent_id=self.seed["peer"],skill_id=skill))["uses"]
        self.assertEqual([(u["actorId"],u["outcome"],u["evidence"]) for u in uses],
                         [(self.seed["worker"],"failure",evidence)])


class OperatorScenarios(LessonFixture):
    seed_mode = "seed-pair"

    def test_raise_exhausted_lesson_budget_in_used_profile(self):
        wf, task = self.wf, self.seed["task"]
        wf.settings["lesson_tasks"] = [task]
        wf.lesson_update(task,"accept","start","Accepted",expected_revision=wf.lessons(task)["revision"])
        for index in range(19):
            wf.lesson_update(task,"adopt" if index%2==0 else "decline",str(index),"Review changed",
                             expected_revision=wf.lessons(task)["revision"],skill_id=self.seed["skill"],digest=self.seed["digest"])
        revision=wf.lessons(task)["revision"]
        with self.assertRaisesRegex(Blocked,"Max lesson updates"):
            wf.lesson_update(task,"complete","done","Reviewed",expected_revision=revision)
        restarted=Workflow(wf.directory,dict(wf.settings,max_lesson_updates=100),wf.call)
        self.assertEqual(restarted.settings_view()["remaining_slots"],{"messages":20,"lesson_updates":80})
        restarted.lesson_update(task,"complete","done","Reviewed",expected_revision=revision)
        self.assertTrue(restarted.retry("lesson-done")["confirmed"])
        self.assertEqual(restarted.settings_view()["remaining_slots"]["lesson_updates"],79)

    def test_two_lessons_across_wakes_with_different_decisions(self):
        task, owner = self.seed["task"], self.seed["peer"]
        settings = dict(self.wf.settings, lesson_tasks=[task], wake_enabled=True, wake_job_id="review")
        def wake():
            return Workflow(self.wf.directory, settings, self.wf.call, run={"job_id":"review"})
        first = wake()
        first.lesson_update(task,"accept","start","Accepted",expected_revision=first.lessons(task)["revision"])
        accepted, skipped = first.lessons(task)["lessons"]
        first.lesson_update(task,"adopt","review","Applicable to diff",skill_id=accepted["id"],
                            digest=accepted["digest"],expected_revision=first.lessons(task)["revision"])
        second = wake()
        reason = "No database migration in this task"
        second.lesson_update(task,"decline","skip",reason,skill_id=skipped["id"],digest=skipped["digest"],
                             expected_revision=second.lessons(task)["revision"])
        second.lesson_update(task,"complete","done","Diff checked",expected_revision=second.lessons(task)["revision"])
        second.lesson_update(task,"success","report","Diff checked",skill_id=accepted["id"],evidence=["Review passed"])
        observed = self.peer("observe-task", dict(agent_id=owner,task_id=task))
        self.assertEqual(observed["status"],"completed")
        self.assertEqual([(d["id"],d["action"],d["reason"]) for d in observed["lessonDecisions"]],
                         [(accepted["id"],"adopt","Applicable to diff"),(skipped["id"],"decline",reason)])
        reports = self.peer("observe",dict(agent_id=owner,skill_id=accepted["id"]))["uses"]
        self.assertEqual([(u["taskId"],u["actorId"],u["evidence"]) for u in reports],
                         [(task,self.seed["worker"],["Review passed"])])
        self.assertEqual(self.peer("observe",dict(agent_id=owner,skill_id=skipped["id"]))["uses"],[])

    def test_deadline_between_wakes_stops_pending_retry_before_transport(self):
        task = self.seed["task"]
        settings = dict(self.wf.settings, lesson_tasks=[task], wake_enabled=True, wake_job_id="review",
                        deadline="2030-01-01T00:00:00Z")
        def lose_receipt(server,tool,args,timeout):
            result = self.wf.call(server,tool,args,timeout)
            if tool == "update_task":
                raise TimeoutError("Synthetic loss after commit")
            return result
        first = Workflow(self.wf.directory,settings,lose_receipt,now=lambda:1893455999,run={"job_id":"review"})
        with self.assertRaisesRegex(Blocked,"unconfirmed"):
            first.lesson_update(task,"accept","start","Accepted",expected_revision=first.lessons(task)["revision"])
        def unexpected(*args,**kwargs):
            self.fail("Expired wake reached the transport")
        later = Workflow(self.wf.directory,settings,unexpected,now=lambda:1893456000,run={"job_id":"review"})
        with self.assertRaisesRegex(Blocked,"expired"):
            later.retry("lesson-start")
        pending, = later.status()["pending"]
        self.assertEqual((pending["key"],pending["attempts"]),("lesson-start",1))
        observed = self.peer("observe-task",dict(agent_id=self.seed["peer"],task_id=task))
        self.assertEqual(observed["status"],"in_progress")
        self.assertEqual(len([h for h in observed["history"] if h.get("requestId")=="lesson-start"]),1)
