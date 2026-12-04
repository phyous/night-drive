// Interpose OpenAL device queries so Blender never touches the (hung) CoreAudio daemon.
#include <stddef.h>
typedef struct ALCdevice ALCdevice; typedef struct ALCcontext ALCcontext; typedef int ALCenum; typedef char ALCchar;
extern const ALCchar *alcGetString(ALCdevice *d, ALCenum p);
extern ALCdevice *alcOpenDevice(const ALCchar *name);
static const ALCchar *my_alcGetString(ALCdevice *d, ALCenum p) { static const ALCchar empty[2] = {0, 0}; return empty; }
static ALCdevice *my_alcOpenDevice(const ALCchar *name) { return NULL; }
__attribute__((used)) static struct { const void *r; const void *o; } interposers[] __attribute__((section("__DATA,__interpose"))) = {
  { (const void *)my_alcGetString, (const void *)alcGetString },
  { (const void *)my_alcOpenDevice, (const void *)alcOpenDevice },
};
