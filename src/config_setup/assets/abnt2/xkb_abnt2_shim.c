#define _GNU_SOURCE
#include <dlfcn.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>

struct xkb_context;
struct xkb_keymap;

struct xkb_rule_names {
    const char *rules;
    const char *model;
    const char *layout;
    const char *variant;
    const char *options;
};

typedef struct xkb_context *(*fn_context_new)(int);
typedef void (*fn_context_unref)(struct xkb_context *);
typedef struct xkb_keymap *(*fn_new_from_names)(
    struct xkb_context *, const struct xkb_rule_names *, int);
typedef char *(*fn_get_as_string)(struct xkb_keymap *, int);
typedef void (*fn_keymap_unref)(struct xkb_keymap *);
typedef struct xkb_keymap *(*fn_new_from_buffer)(
    struct xkb_context *, const char *, size_t, int, int);

static void *resolve_xkb(const char *name) {
    void *sym = dlvsym(RTLD_NEXT, name, "V_0.5.0");
    if (!sym) sym = dlsym(RTLD_NEXT, name);
    return sym;
}

__attribute__((constructor))
static void strip_self_from_ld_preload(void) {
    const char *preload = getenv("LD_PRELOAD");
    if (!preload || !*preload) return;

    Dl_info info;
    if (!dladdr((void *)strip_self_from_ld_preload, &info) || !info.dli_fname) {
        return;
    }
    const char *self = info.dli_fname;
    size_t self_len = strlen(self);

    char *copy = strdup(preload);
    if (!copy) return;

    char *out = malloc(strlen(preload) + 1);
    if (!out) {
        free(copy);
        return;
    }
    out[0] = '\0';

    char *saveptr = NULL;
    char *tok = strtok_r(copy, " :", &saveptr);
    int first = 1;
    while (tok) {
        if (!(strlen(tok) == self_len && strcmp(tok, self) == 0)) {
            if (!first) strcat(out, ":");
            strcat(out, tok);
            first = 0;
        }
        tok = strtok_r(NULL, " :", &saveptr);
    }

    if (out[0] == '\0') {
        unsetenv("LD_PRELOAD");
    } else {
        setenv("LD_PRELOAD", out, 1);
    }

    free(out);
    free(copy);
}

struct xkb_keymap *xkb_keymap_new_from_buffer(
    struct xkb_context *context,
    const char *buffer,
    size_t length,
    int format,
    int flags
) {
    fn_new_from_buffer orig = (fn_new_from_buffer)resolve_xkb("xkb_keymap_new_from_buffer");
    if (!orig) return NULL;

    fn_context_new ctx_new = (fn_context_new)resolve_xkb("xkb_context_new");
    fn_context_unref ctx_unref = (fn_context_unref)resolve_xkb("xkb_context_unref");
    fn_new_from_names new_from_names = (fn_new_from_names)resolve_xkb("xkb_keymap_new_from_names");
    fn_get_as_string get_as_string = (fn_get_as_string)resolve_xkb("xkb_keymap_get_as_string");
    fn_keymap_unref km_unref = (fn_keymap_unref)resolve_xkb("xkb_keymap_unref");

    if (context && ctx_new && ctx_unref && new_from_names && get_as_string && km_unref) {
        /* GPUI creates its xkb_context with XKB_CONTEXT_NO_DEFAULT_INCLUDES (1),
           so compile ABNT2 in a temporary default context and pass the serialized
           keymap text to orig() with GPUI's own context. */
        struct xkb_context *tmp_ctx = ctx_new(0);
        if (tmp_ctx) {
            struct xkb_rule_names names = {
                .rules = "evdev",
                .model = "abnt2",
                .layout = "br",
                .variant = NULL,
                .options = NULL,
            };
            struct xkb_keymap *tmp_km = new_from_names(tmp_ctx, &names, 0);
            if (tmp_km) {
                char *km_str = get_as_string(tmp_km, 1 /* XKB_KEYMAP_FORMAT_TEXT_V1 */);
                km_unref(tmp_km);
                ctx_unref(tmp_ctx);
                if (km_str) {
                    struct xkb_keymap *res = orig(context, km_str, strlen(km_str), format, flags);
                    free(km_str);
                    if (res) return res;
                }
            } else {
                ctx_unref(tmp_ctx);
            }
        }
    }

    return orig(context, buffer, length, format, flags);
}
