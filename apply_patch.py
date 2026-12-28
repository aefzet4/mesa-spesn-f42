#!/usr/bin/env python3
# Patch lfdevs/mesa-for-android-container (27.0.0-devel) for Qualcomm msm_drm + KGSL kmsro renderonly

p1 = '/tmp/mesa/src/gallium/drivers/freedreno/freedreno_screen.c'
s1 = open(p1).read()
old1 = 'screen->kgsl_dmabuf = screen->is_kgsl && fd_kgsl_dmabuf_enabled();'
new1 = 'screen->kgsl_dmabuf = screen->is_kgsl && (ro != NULL || fd_kgsl_dmabuf_enabled());'
assert old1 in s1, 'freedreno_screen.c anchor not found'
open(p1, 'w').write(s1.replace(old1, new1, 1))

p2 = '/tmp/mesa/src/gallium/winsys/kmsro/drm/kmsro_drm_winsys.c'
s2 = open(p2).read()
old2_inc = '#include "util/u_memory.h"'
new2_inc = '#include "util/u_memory.h"\n#include "util/u_debug.h"'
assert old2_inc in s2, 'kmsro include anchor not found'
s2 = s2.replace(old2_inc, new2_inc, 1)

old2_head = """   gpu_fds = pipe_loader_get_compatible_render_capable_device_fds(kms_fd, &n_devices);
   if (n_devices == 0) {
      goto out;
   }"""
new2_head = """#if defined(GALLIUM_FREEDRENO)
   if (debug_get_bool_option("FD_FORCE_KGSL", false)) {
      int kgsl_fd = open("/dev/kgsl-3d0", O_RDWR | O_CLOEXEC);
      if (kgsl_fd >= 0) {
         struct renderonly *ro = CALLOC_STRUCT(renderonly);
         if (ro) {
            ro->kms_fd = kms_fd;
            ro->gpu_fd = kgsl_fd;
            ro->destroy = kmsro_ro_destroy;
            ro->create_for_resource = renderonly_create_kms_dumb_buffer_for_resource;
            util_sparse_array_init(&ro->bo_map, sizeof(struct renderonly_scanout), 64);
            simple_mtx_init(&ro->bo_map_lock, mtx_plain);
            screen = fd_drm_screen_create_renderonly(ro->gpu_fd, ro, config);
            if (screen && screen->caps.graphics)
               goto out;
            if (screen) {
               screen->destroy(screen);
               screen = NULL;
            } else {
               kmsro_ro_destroy(ro);
            }
         } else {
            close(kgsl_fd);
         }
      }
   }
#endif

   gpu_fds = pipe_loader_get_compatible_render_capable_device_fds(kms_fd, &n_devices);
   if (n_devices == 0) {
      goto out;
   }"""
assert old2_head in s2, 'kmsro head anchor not found'
s2 = s2.replace(old2_head, new2_head, 1)
open(p2, 'w').write(s2)
print('Patches applied cleanly!')
