#ifndef BAG2JP_LOBBY_CLIENT_H
#define BAG2JP_LOBBY_CLIENT_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define LOBBY_MAX_ROOMS 32
#define LOBBY_MAX_CHAT  64

typedef struct {
    int room_id;
    char room_name[48];
    char host_name[32];
    int players;
    int max_players;
    char state[16]; /* "Waiting" | "Playing" */
} LobbyRoomSummary;

typedef struct {
    char sender[32];
    char text[208];
} LobbyChatMsg;

typedef struct {
    int connected;
    int in_room;
    int is_host;
    int room_id;
    char room_name[48];
    char host_name[32];
    int host_avatar;
    char guest_name[32];
    int guest_avatar;
    int guest_ready;
    int host_char, host_pose;   /* 3D avatar model/pose; -1 = peer did not send it */
    int guest_char, guest_pose;
    char bgm[96]; /* room music: CD track file name, "" = default */
    int bgm_shuffle; /* room music mode: 0 repeat current track, 1 shuffle */
    char room_state[16];

    int match_started;
    char match_room_code[64];
    char last_error[128];

    int room_count;
    LobbyRoomSummary rooms[LOBBY_MAX_ROOMS];

    int chat_count;
    unsigned chat_seq; /* bumps on every appended message */
    LobbyChatMsg chat[LOBBY_MAX_CHAT];
} LobbyClientState;

int bag2jp_lobby_connect(const char* host, uint16_t port);
void bag2jp_lobby_disconnect(void);
void bag2jp_lobby_poll(void);
const LobbyClientState* bag2jp_lobby_state(void);

int bag2jp_lobby_list_rooms(void);
int bag2jp_lobby_create_room(const char* room_name, const char* player_name, int avatar_id, uint32_t content_id);
int bag2jp_lobby_join_room(int room_id, const char* player_name, int avatar_id, uint32_t content_id);
int bag2jp_lobby_leave_room(void);
int bag2jp_lobby_set_ready(int ready);
int bag2jp_lobby_set_avatar(int avatar_id);
/* Local 3D avatar model and pose, sent with the room state, join and avatar events. */
void bag2jp_lobby_set_local_look(int avatar_char, int avatar_pose);
/* Either player may pick the room music; the host owns and republishes it. */
void bag2jp_lobby_set_bgm(const char* track);
void bag2jp_lobby_set_bgm_shuffle(int shuffle);
int bag2jp_lobby_send_chat(const char* text);
int bag2jp_lobby_start_match(void);
int bag2jp_lobby_finish_match(void);
void bag2jp_lobby_kick_disconnected_guest(void);
int bag2jp_lobby_kick_guest(void);

#ifdef __cplusplus
}
#endif

#endif /* BAG2JP_LOBBY_CLIENT_H */
