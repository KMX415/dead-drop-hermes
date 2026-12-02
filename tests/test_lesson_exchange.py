import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from plugin.runtime import Blocked, Workflow

FIXTURE = Path(__file__).with_name("lesson-peer.mjs")


class LessonExchange(unittest.TestCase):
    def test_toolkit_peer_receives_hermes_outcome(self):
        with tempfile.TemporaryDirectory() as directory:
            def peer(mode, payload=None):
                raw = subprocess.check_output(["node", str(FIXTURE), str(Path(directory)/"state.json"), mode],
                                              input=json.dumps(payload), text=True)
                return json.loads(raw)

            seed = peer("seed")
            task, skill = seed["task"], seed["skill"]
            def transport(server, tool, args, timeout):
                result = peer("hermes", dict(tool=tool,args=args,repo="peer/test",token="synthetic"))
                return {"ok":True,"result":result}
            wf = Workflow(directory, dict(active=True, mailbox="peer/test", server="dead-drop-peer--test",
                          worker=seed["worker"], peers=[seed["peer"]], scope="Review fixture",
                          deadline="2099-01-01T00:00:00Z"), transport)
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
            self.assertEqual(context["instructions"]["steps"], ["Read the diff"])
            change("accept","start",expected_revision=context["revision"])
            change("adopt","pick",expected_revision=wf.lessons(task)["revision"],skill_id=skill,digest=seed["digest"])
            change("complete","done",expected_revision=wf.lessons(task)["revision"])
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
