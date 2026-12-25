// Everything a three.js game needs to show dog.glb exactly like the drawings.
//   const gltf = await new GLTFLoader().loadAsync('dog.glb');
//   const look = await dressDog(gltf);  scene.add(gltf.scene, look.lights);
//   every frame, before rendering:  look.update(camera);
import * as THREE from 'three';

export async function dressDog(gltf) {
  const info = gltf.asset.extras, side = await gltf.parser.getDependency('texture', info.sideTexture), dog = gltf.scene;
  side.flipY = false; side.colorSpace = THREE.SRGBColorSpace; side.anisotropy = 8;
  const eye = { value: new THREE.Vector3(0, 0, 1) };                       // where the camera is, as the dog sees it
  dog.traverse(o => {
    if (!o.isMesh) return;
    const old = o.material, hair = old.alphaTest > 0; old.map.anisotropy = 8;
    const m = o.material = new THREE.MeshLambertMaterial({ map: old.map, name: old.name, alphaTest: old.alphaTest, alphaToCoverage: hair });
    o.frustumCulled = false; o.castShadow = !hair;
    m.onBeforeCompile = s => {
      s.uniforms.eyeDir = eye; s.uniforms.sideMap = { value: side };
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform vec3 eyeDir; varying float vMix;').replace('#include <begin_vertex>', '#include <begin_vertex>\n' + (hair
        // hair along the outline: only seen from the side it was drawn from, it gets shorter when the camera turns away
        ? 'vec3 from = abs( normal.x ) > abs( normal.z ) ? vec3( sign( normal.x ), 0., 0. ) : vec3( 0., 0., sign( normal.z ) ); vMix = smoothstep( .80, .95, dot( from, eyeDir ) ); if ( vMix <= 0. ) transformed *= 0.;'
        // two sets of paint: front and back, and the sides. In between, every spot takes the drawing that saw it best
        : 'vec3 an = abs( normal ); float turn = abs( eyeDir.x ) / max( length( eyeDir.xz ), .001 ); vMix = smoothstep( -.16, .16, ( an.x - an.z ) / max( an.x + an.z, .05 ) * .8 + 2. * ( smoothstep( .70, .97, turn ) - smoothstep( .70, .26, turn ) ) );'));
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D sideMap; varying float vMix;').replace('#include <map_fragment>', hair
        ? '#include <map_fragment>\ndiffuseColor.a *= vMix;'
        : 'diffuseColor *= mix( texture2D( map, vMapUv ), texture2D( sideMap, vMapUv ), vMix );');
    };
  });
  // the light of the drawings: soft from all around, and a warm sun from the viewer's left. It turns with the camera.
  const lights = new THREE.Group(), L = info.light, tint = c => new THREE.Color().setRGB(c[0] * Math.PI, c[1] * Math.PI, c[2] * Math.PI, THREE.LinearSRGBColorSpace);
  const hemi = new THREE.HemisphereLight(0, 0, 1); hemi.color.copy(tint(L.sky)); hemi.groundColor.copy(tint(L.ground));
  const sun = new THREE.DirectionalLight(tint(L.sun), 1); sun.position.fromArray(L.sunFrom).multiplyScalar(3); lights.add(hemi, sun, sun.target);
  const v = new THREE.Vector3(), q = new THREE.Quaternion();
  return { lights, sun, hemi, info, update(camera) {
    camera.getWorldPosition(v); const p = dog.getWorldPosition(new THREE.Vector3()); lights.position.copy(p); lights.rotation.y = Math.atan2(v.x - p.x, v.z - p.z);
    v.sub(p); v.y = (v.y - .5) * .5; eye.value.copy(v.normalize().applyQuaternion(dog.getWorldQuaternion(q).invert()));
  } };
}
