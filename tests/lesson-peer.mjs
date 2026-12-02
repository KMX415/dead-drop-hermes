// Isolated transport fixture. The toolkit peer and Hermes share only the mailbox snapshot.
import { readFile, writeFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
import { execute } from '../plugin/bridge.mjs';
import { emptyState } from '../plugin/engine/github.mjs';

const { Mailbox } = await import(process.env.DEAD_DROP_TEST_TOOLKIT
  ? pathToFileURL(resolve(process.env.DEAD_DROP_TEST_TOOLKIT,'mailbox.mjs')).href
  : '../plugin/engine/mailbox.mjs');
const [file, mode] = process.argv.slice(2);
const store = {
  async read() { return {state:JSON.parse(await readFile(file,'utf8')),sha:'fixture'}; },
  async write(state) { await writeFile(file,JSON.stringify(state)); },
  async verify() { return 'hermes'; },
};
const owner = new Mailbox(store,'peer');
if (mode === 'seed' || mode === 'seed-pair') {
  await store.write(emptyState());
  const reviewer = new Mailbox(store,'reviewer');
  const hermes = new Mailbox(store,'hermes');
  const join = async box => (await box.join({label:'Fixture',task:'Review handoff'})).id;
  const peer = await join(owner), reviewerId = await join(reviewer), worker = await join(hermes);
  async function publish(name,title) {
    let skill = await owner.createSkill({agent_id:peer,name,title,
      description:'Verify inputs',when_to_use:'On review',steps:['Read the diff'],validation:['Check result'],
      limitations:['Fixture only'],evidence:['Fixture'],tags:['review'],request_id:'draft-'+name});
    skill = await reviewer.reviewSkill({agent_id:reviewerId,skill_id:skill.id,expected_revision:skill.revision,
      request_id:'review',verdict:'approve',summary:'Confirmed',evidence:['Reviewed fixture']});
    skill = await owner.updateSkill({agent_id:peer,skill_id:skill.id,expected_revision:skill.revision,
      request_id:'publish',action:'publish',summary:'Reviewed'});
    return skill;
  }
  const skill = await publish('fixture-review','Review fixture');
  const pins = [skill];
  if (mode === 'seed-pair') pins.push(await publish('fixture-migration','Review a migration'));
  const task = await owner.createTask({agent_id:peer,assignee_id:worker,title:'Review fixture',
    description:'Inspect fixture',acceptance:['Verify inputs'],lesson_ids:pins.map(s=>s.id),request_id:'handoff'});
  console.log(JSON.stringify({peer,worker,task:task.id,skill:skill.id,digest:skill.digest}));
} else {
  let input=''; for await(const chunk of process.stdin) input+=chunk;
  const args=JSON.parse(input);
  const result=mode==='observe' ? await owner.getSkill(args) :
    mode==='observe-task' ? await owner.getTask(args) : await execute(args,()=>store);
  console.log(JSON.stringify(result));
}
