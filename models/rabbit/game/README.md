# Rabbit, in 3D

| File | What it is |
| --- | --- |
| `rabbit.glb` | The model: 38 bones, 26 face shapes, 17 movements, one 3072 x 3072 picture |
| `character.js` | Brings him to life in three.js: drawn light, hair, soft ears and coat, faces, eyes, speech |
| `try-it.html` | Everything to try out, in one file. Works without internet |
| `pictures/` | The drawings above the model, and every movement from the side |
| `source/` | The scripts that build him |

![The drawings above, the 3D model below](pictures/drawing-and-model.jpg)

He is 0.9 units tall, stands on y = 0 and looks towards +z.

## In a three.js game

Tested with three.js 0.188.

```js
import { Character } from './character.js';

const rabbit = await Character.load('rabbit.glb', { fur: 'high' });   // 'high' computer, 'low' phone, 'off' far away
scene.add(rabbit.object);

rabbit.play('walk');              // a movement that repeats
await rabbit.play('wave');        // a movement that ends; afterwards he goes back to the last repeating one
rabbit.feel('joy');               // a mood; feel(null) = the mood that belongs to the movement
rabbit.lookAt(camera);            // or any object or point; lookAt(null) = he looks around by himself
rabbit.say('Hello there!');       // moves the mouth, gives back the number of seconds
rabbit.listen(analyser);          // or moves it with a sound (THREE.AudioAnalyser)
rabbit.tint(0xffc8a0);            // the light of your world: evening, night, ...

// for every picture:
rabbit.update(secondsSinceLastPicture, camera);
```

To walk over the ground without sliding feet, move him by `rabbit.speedOf('walk') * seconds`.

**Movements that repeat:** idle, lookAround, walk, run, hop, dance, talk, sad, shy, sleep, sit
**Movements that end:** jump, wave, cheer, nod, shakeNo, pickUp
**Moods:** neutral, happy, excited, joy, laugh, love, proud, curious, surprised, shy, sad, scared, angry, wink, sleepy, asleep

He has no lights to set up: the light is painted, as in the drawing. He throws shadows, but does not receive them.

## In Blender

Open it with File > Import > glTF 2.0. Bones, face shapes and movements are all in the file. Two things exist only in
`character.js`: the hair at the outline, and painted light that follows him when he turns. In Blender the light is
fixed to the model as a vertex colour. This has not been tried in Blender itself; the file passes the official glTF
checker without errors.

## How close is he to the drawings?

Measured with `tools/compare.py` from the 2d-models repository, on pictures from a real browser:

| View | Outline (at least 0.95) | Colour difference (at most 6) | Result |
| --- | --- | --- | --- |
| Front | 0.962 | 2.8 | passes |
| Side | 0.900 | 12.7 | does not pass |
| Back | 0.914 | 7.8 | does not pass |

The three drawings do not show exactly the same rabbit: in the side drawing the head is about 5% smaller and the ears
hang lower. One solid model cannot match all three, so the front drawing wins, which is the rule of the repository.

## How he was made

`source/` holds the scripts that build him from the drawings. They are kept so that he can be changed later; the game
does not need them. They expect this repository at `source/repo`, a Python environment at `source/venv`, `npm install`
in `source/`, and a headless Chrome in `source/browser`. `./all.sh shape` then builds everything.
