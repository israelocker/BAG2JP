/* Real-time 60 FPS 3D software rasterizer for Big-Head Online Avatars (.b2m format).
 * Included by bag2jp_lobby_ui.c; draws directly into s_lobby_canvas (LOBBY_CW x LOBBY_CH)
 * with a Z-buffer, textured + vertex-colored triangles, smooth 60 FPS keyframe interpolation,
 * and the native 4.0x Capoeira big-head transform. Works identically on Vulkan and OpenGL. */

typedef struct {
    uint16_t w, h;
    uint8_t* px;
} B2Tex;

typedef struct {
    int16_t parent;
    uint8_t is_head;
    uint32_t n_verts;
    float* verts;   /* n_verts * 3 */
    float* wpos;    /* scratch: n_verts * 3 world positions */
} B2Node;

typedef struct {
    int16_t tex;
    uint16_t n0, v0, n1, v1, n2, v2;
    float u0, vv0, u1, vv1, u2, vv2;
    uint8_t r, g, b, a;
    uint8_t br, bg, bb, has_base;
} B2Tri;

typedef struct {
    uint16_t n_frames, n_nodes;
    float* mats;    /* n_frames * n_nodes * 12 (t[3] + R[9]) */
} B2Anim;

typedef struct {
    int char_id;
    uint16_t n_nodes, n_tex, n_anims;
    uint32_t n_tris;
    int16_t head_node;
    float neck_frac;
    float cx, cy, cz, span;
    B2Tex* tex;
    B2Node* nodes;
    B2Tri* tris;
    B2Anim* anims;
} B2Model;

static B2Model s_b2m = { .char_id = -1 };
static float* s_b2_zbuf = NULL;
static int s_b2_zcap = 0;

static void b2m_free(B2Model* m) {
    if (m->tex) { for (int i = 0; i < m->n_tex; ++i) free(m->tex[i].px); free(m->tex); }
    if (m->nodes) { for (int i = 0; i < m->n_nodes; ++i) { free(m->nodes[i].verts); free(m->nodes[i].wpos); } free(m->nodes); }
    if (m->anims) { for (int i = 0; i < m->n_anims; ++i) free(m->anims[i].mats); free(m->anims); }
    free(m->tris);
    memset(m, 0, sizeof(*m));
    m->char_id = -1;
}

static void b2m_release_all(void) {
    b2m_free(&s_b2m);
    free(s_b2_zbuf);
    s_b2_zbuf = NULL;
    s_b2_zcap = 0;
}

static const B2Model* b2m_get(int char_id) {
    if (char_id < 0 || char_id >= BAG2_CLIP_CHARS) char_id = 0;
    if (s_b2m.char_id == char_id && s_b2m.nodes) return &s_b2m;
    b2m_free(&s_b2m);
    s_b2m.char_id = char_id;
    char path[160];
    snprintf(path, sizeof(path), "online_avatars/models/c%d.b2m", char_id);
    FILE* f = fopen(path, "rb");
    if (!f) return NULL;
    char magic[4];
    if (fread(magic, 1, 4, f) != 4 || memcmp(magic, "B2M1", 4) != 0) { fclose(f); return NULL; }
    if (fread(&s_b2m.n_nodes, 2, 1, f) != 1 || fread(&s_b2m.n_tris, 4, 1, f) != 1 ||
        fread(&s_b2m.n_tex, 2, 1, f) != 1 || fread(&s_b2m.n_anims, 2, 1, f) != 1 ||
        fread(&s_b2m.head_node, 2, 1, f) != 1 || fread(&s_b2m.neck_frac, 4, 1, f) != 1 ||
        fread(&s_b2m.cx, 4, 1, f) != 1 || fread(&s_b2m.cy, 4, 1, f) != 1 ||
        fread(&s_b2m.cz, 4, 1, f) != 1 || fread(&s_b2m.span, 4, 1, f) != 1) {
        fclose(f); b2m_free(&s_b2m); return NULL;
    }
    s_b2m.tex = (B2Tex*)calloc(s_b2m.n_tex ? s_b2m.n_tex : 1, sizeof(B2Tex));
    for (int i = 0; i < s_b2m.n_tex; ++i) {
        uint16_t w = 0, h = 0;
        if (fread(&w, 2, 1, f) != 1 || fread(&h, 2, 1, f) != 1) { fclose(f); b2m_free(&s_b2m); return NULL; }
        size_t sz = (size_t)w * (size_t)h * 4u;
        s_b2m.tex[i].w = w; s_b2m.tex[i].h = h;
        s_b2m.tex[i].px = (uint8_t*)malloc(sz);
        if (!s_b2m.tex[i].px || fread(s_b2m.tex[i].px, 1, sz, f) != sz) { fclose(f); b2m_free(&s_b2m); return NULL; }
    }
    s_b2m.nodes = (B2Node*)calloc(s_b2m.n_nodes ? s_b2m.n_nodes : 1, sizeof(B2Node));
    for (int i = 0; i < s_b2m.n_nodes; ++i) {
        uint8_t pad = 0;
        if (fread(&s_b2m.nodes[i].parent, 2, 1, f) != 1 || fread(&s_b2m.nodes[i].is_head, 1, 1, f) != 1 ||
            fread(&pad, 1, 1, f) != 1 || fread(&s_b2m.nodes[i].n_verts, 4, 1, f) != 1) {
            fclose(f); b2m_free(&s_b2m); return NULL;
        }
        uint32_t nv = s_b2m.nodes[i].n_verts;
        if (nv > 0) {
            s_b2m.nodes[i].verts = (float*)malloc((size_t)nv * 3u * sizeof(float));
            s_b2m.nodes[i].wpos  = (float*)malloc((size_t)nv * 3u * sizeof(float));
            if (!s_b2m.nodes[i].verts || !s_b2m.nodes[i].wpos ||
                fread(s_b2m.nodes[i].verts, sizeof(float), (size_t)nv * 3u, f) != (size_t)nv * 3u) {
                fclose(f); b2m_free(&s_b2m); return NULL;
            }
        }
    }
    s_b2m.tris = (B2Tri*)calloc(s_b2m.n_tris ? s_b2m.n_tris : 1, sizeof(B2Tri));
    for (uint32_t i = 0; i < s_b2m.n_tris; ++i) {
        B2Tri* t = &s_b2m.tris[i];
        if (fread(&t->tex, 2, 1, f) != 1 ||
            fread(&t->n0, 2, 1, f) != 1 || fread(&t->v0, 2, 1, f) != 1 ||
            fread(&t->n1, 2, 1, f) != 1 || fread(&t->v1, 2, 1, f) != 1 ||
            fread(&t->n2, 2, 1, f) != 1 || fread(&t->v2, 2, 1, f) != 1 ||
            fread(&t->u0, 4, 6, f) != 6 || fread(&t->r, 1, 8, f) != 8) {
            fclose(f); b2m_free(&s_b2m); return NULL;
        }
    }
    s_b2m.anims = (B2Anim*)calloc(s_b2m.n_anims ? s_b2m.n_anims : 1, sizeof(B2Anim));
    for (int i = 0; i < s_b2m.n_anims; ++i) {
        uint16_t nf = 0, nn = 0;
        if (fread(&nf, 2, 1, f) != 1 || fread(&nn, 2, 1, f) != 1) { fclose(f); b2m_free(&s_b2m); return NULL; }
        size_t cnt = (size_t)nf * (size_t)nn * 12u;
        s_b2m.anims[i].n_frames = nf; s_b2m.anims[i].n_nodes = nn;
        s_b2m.anims[i].mats = (float*)malloc(cnt * sizeof(float));
        if (!s_b2m.anims[i].mats || fread(s_b2m.anims[i].mats, sizeof(float), cnt, f) != cnt) {
            fclose(f); b2m_free(&s_b2m); return NULL;
        }
    }
    fclose(f);
    return &s_b2m;
}

static void draw_anim_avatar(const Ps1Canvas* c, float nx, float ny, float nw, float nh, int char_id, int pose_id) {
    const B2Model* m = b2m_get(char_id);
    if (!m || !s_lobby_canvas || m->n_anims == 0) return;
    if (pose_id < 0 || pose_id >= m->n_anims) pose_id = 0;
    const B2Anim* an = &m->anims[pose_id];
    if (an->n_frames == 0 || !an->mats) return;

    int dx = c->ox + (int)(nx * c->cw), dy = c->oy + (int)(ny * c->ch);
    int dw = (int)(nw * c->cw), dh = (int)(nh * c->ch);
    if (dw <= 0 || dh <= 0) return;
    if (dw * dh > s_b2_zcap) {
        s_b2_zcap = dw * dh;
        free(s_b2_zbuf);
        s_b2_zbuf = (float*)malloc((size_t)s_b2_zcap * sizeof(float));
    }
    if (!s_b2_zbuf) return;
    for (int i = 0; i < dw * dh; ++i) s_b2_zbuf[i] = 1e30f;

    /* Smooth 60 FPS playback: 30 native keyframes/sec for BAG1/BAG2; BAG3 motions have 105-535 frames compressed to 60 */
    int is_bag3 = (m->head_node >= 0 && m->head_node < m->n_nodes && m->nodes[m->head_node].n_verts == 0);
    double kps = is_bag3 ? ((pose_id == 1 || pose_id == 3) ? 0.009 : 0.022) : 0.030;
    double fpos = fmod((double)SDL_GetTicks() * kps, (double)an->n_frames);
    int f0 = (int)fpos % an->n_frames;
    int f1 = (f0 + 1) % an->n_frames;
    float alpha = (float)(fpos - floor(fpos));
    const float* m0_base = an->mats + (size_t)f0 * an->n_nodes * 12u;
    const float* m1_base = an->mats + (size_t)f1 * an->n_nodes * 12u;

    /* Transform all node vertices into world space */
    for (int ni = 0; ni < m->n_nodes; ++ni) {
        B2Node* nd = &m->nodes[ni];
        if (nd->n_verts == 0) continue;
        const float* a0 = m0_base + (size_t)ni * 12u;
        const float* a1 = m1_base + (size_t)ni * 12u;
        float M[12];
        for (int k = 0; k < 12; ++k) M[k] = a0[k] + (a1[k] - a0[k]) * alpha;
        for (uint32_t vi = 0; vi < nd->n_verts; ++vi) {
            float vx = nd->verts[vi * 3 + 0], vy = nd->verts[vi * 3 + 1], vz = nd->verts[vi * 3 + 2];
            nd->wpos[vi * 3 + 0] = M[0] + M[3] * vx + M[4] * vy + M[5] * vz;
            nd->wpos[vi * 3 + 1] = M[1] + M[6] * vx + M[7] * vy + M[8] * vz;
            nd->wpos[vi * 3 + 2] = M[2] + M[9] * vx + M[10] * vy + M[11] * vz;
        }
    }

    /* Apply exact native 4.0x Capoeira big-head transform + welded-neck blend */
    if (m->head_node >= 0 && m->head_node < m->n_nodes) {
        const B2Node* hn = &m->nodes[m->head_node];
        float px = 0.0f, py = 0.0f, pz = 0.0f, min_y = 0.0f, head_h = 0.0f;
        int valid = 0;
        if (hn->n_verts > 0) {
            /* BAG1 / BAG2: pivot from the skull/face node ONLY (never hanging hair/pigtails) */
            min_y = 1e30f;
            float max_y = -1e30f, sum_x = 0.0f, sum_z = 0.0f;
            for (uint32_t vi = 0; vi < hn->n_verts; ++vi) {
                float x = hn->wpos[vi * 3 + 0], y = hn->wpos[vi * 3 + 1], z = hn->wpos[vi * 3 + 2];
                if (y < min_y) min_y = y;
                if (y > max_y) max_y = y;
                sum_x += x; sum_z += z;
            }
            head_h = max_y - min_y;
            float nf_abs = fabsf(m->neck_frac);
            px = sum_x / (float)hn->n_verts;
            py = min_y + head_h * nf_abs;
            pz = sum_z / (float)hn->n_verts;
            valid = 1;
        } else if (m->neck_frac > 0.0f) {
            /* BAG3 merged torso+hood (Bat, Meat, Duck): pivot at head vertices' (mean_x, min_y, mean_z) so 4x stays centered 360 deg */
            float h_min_y = 1e30f, h_sx = 0.0f, h_sz = 0.0f;
            uint32_t h_cnt = 0;
            for (int ni = 0; ni < m->n_nodes; ++ni) {
                const B2Node* nd = &m->nodes[ni];
                if (!nd->is_head || nd->n_verts == 0) continue;
                for (uint32_t vi = 0; vi < nd->n_verts; ++vi) {
                    float x = nd->wpos[vi * 3 + 0], y = nd->wpos[vi * 3 + 1], z = nd->wpos[vi * 3 + 2];
                    if (y < h_min_y) h_min_y = y;
                    h_sx += x; h_sz += z; h_cnt++;
                }
            }
            if (h_cnt > 0) {
                px = h_sx / (float)h_cnt;
                py = h_min_y;
                pz = h_sz / (float)h_cnt;
                valid = 1;
            }
        } else {
            /* BAG3 dedicated head bone: pivot at its exact world joint translation */
            const float* a0 = m0_base + (size_t)m->head_node * 12u;
            const float* a1 = m1_base + (size_t)m->head_node * 12u;
            px = a0[0] + (a1[0] - a0[0]) * alpha;
            py = a0[1] + (a1[1] - a0[1]) * alpha;
            pz = a0[2] + (a1[2] - a0[2]) * alpha;
            valid = 1;
        }
        if (valid) {
            float nf = m->neck_frac;
            const float scale = 4.0f;
            for (int ni = 0; ni < m->n_nodes; ++ni) {
                B2Node* nd = &m->nodes[ni];
                if (!nd->is_head || nd->n_verts == 0) continue;
                for (uint32_t vi = 0; vi < nd->n_verts; ++vi) {
                    float x = nd->wpos[vi * 3 + 0], y = nd->wpos[vi * 3 + 1], z = nd->wpos[vi * 3 + 2];
                    float s = scale;
                    if (ni == m->head_node && head_h > 1e-3f && nf > 0.0f) {
                        float t = (y - min_y) / (head_h * nf);
                        if (t < 0.0f) t = 0.0f; else if (t > 1.0f) t = 1.0f;
                        s = 1.0f + (scale - 1.0f) * t;
                    }
                    nd->wpos[vi * 3 + 0] = px + (x - px) * s;
                    nd->wpos[vi * 3 + 1] = py + (y - py) * s;
                    nd->wpos[vi * 3 + 2] = pz + (z - pz) * s;
                }
            }
        }
    }

    /* Keep camera centered on the character each frame while keeping span fixed (no zoom pulsing) */
    float min_bx = 1e30f, max_bx = -1e30f, min_by = 1e30f, max_by = -1e30f, min_bz = 1e30f, max_bz = -1e30f;
    for (int ni = 0; ni < m->n_nodes; ++ni) {
        const B2Node* nd = &m->nodes[ni];
        for (uint32_t vi = 0; vi < nd->n_verts; ++vi) {
            float x = nd->wpos[vi * 3 + 0], y = nd->wpos[vi * 3 + 1], z = nd->wpos[vi * 3 + 2];
            if (x < min_bx) min_bx = x; if (x > max_bx) max_bx = x;
            if (y < min_by) min_by = y; if (y > max_by) max_by = y;
            if (z < min_bz) min_bz = z; if (z > max_bz) max_bz = z;
        }
    }
    if (min_by < -2.0f) min_by = 0.0f;
    float cx = (min_bx < max_bx) ? (min_bx + max_bx) * 0.5f : m->cx;
    float cy = (min_by < max_by) ? (min_by + max_by) * 0.5f : m->cy;
    float cz = (min_bz < max_bz) ? (min_bz + max_bz) * 0.5f : m->cz;
    float span = m->span > 1.0f ? m->span * 1.05f : 100.0f;

    /* Orthographic projection (yaw 180 deg = facing camera: x' = -x, y' = y, depth = -z) */
    float pscale = (float)(dw < dh ? dw : dh) / span;
    float hcx = (float)dw * 0.5f, hcy = (float)dh * 0.5f;

    for (uint32_t ti = 0; ti < m->n_tris; ++ti) {
        const B2Tri* tr = &m->tris[ti];
        const float* p0 = m->nodes[tr->n0].wpos + (size_t)tr->v0 * 3u;
        const float* p1 = m->nodes[tr->n1].wpos + (size_t)tr->v1 * 3u;
        const float* p2 = m->nodes[tr->n2].wpos + (size_t)tr->v2 * 3u;

        float x0 = hcx - (p0[0] - cx) * pscale, y0 = hcy - (p0[1] - cy) * pscale, z0 = -(p0[2] - cz);
        float x1 = hcx - (p1[0] - cx) * pscale, y1 = hcy - (p1[1] - cy) * pscale, z1 = -(p1[2] - cz);
        float x2 = hcx - (p2[0] - cx) * pscale, y2 = hcy - (p2[1] - cy) * pscale, z2 = -(p2[2] - cz);

        float area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0);
        if (fabsf(area) < 0.25f) continue;
        float inv_area = 1.0f / area;

        int minx = (int)floorf(fminf(x0, fminf(x1, x2))); if (minx < 0) minx = 0;
        int maxx = (int)ceilf (fmaxf(x0, fmaxf(x1, x2))); if (maxx >= dw) maxx = dw - 1;
        int miny = (int)floorf(fminf(y0, fminf(y1, y2))); if (miny < 0) miny = 0;
        int maxy = (int)ceilf (fmaxf(y0, fmaxf(y1, y2))); if (maxy >= dh) maxy = dh - 1;

        const B2Tex* tx = (tr->tex >= 0 && tr->tex < m->n_tex) ? &m->tex[tr->tex] : NULL;
        for (int py = miny; py <= maxy; ++py) {
            int cy_canv = dy + py; if (cy_canv < 0 || cy_canv >= LOBBY_CH) continue;
            float fy = (float)py + 0.5f;
            for (int px = minx; px <= maxx; ++px) {
                int cx_canv = dx + px; if (cx_canv < 0 || cx_canv >= LOBBY_CW) continue;
                float fx = (float)px + 0.5f;
                float w0 = ((x1 - fx) * (y2 - fy) - (y1 - fy) * (x2 - fx)) * inv_area;
                float w1 = ((x2 - fx) * (y0 - fy) - (y2 - fy) * (x0 - fx)) * inv_area;
                float w2 = 1.0f - w0 - w1;
                if (w0 < 0.0f || w1 < 0.0f || w2 < 0.0f) continue;
                float z = w0 * z0 + w1 * z1 + w2 * z2;
                int zi = py * dw + px;
                if (z >= s_b2_zbuf[zi]) continue;

                unsigned rr = tr->r, gg = tr->g, bb = tr->b;
                if (tx && tx->px) {
                    int tu = (int)(w0 * tr->u0 + w1 * tr->u1 + w2 * tr->u2);
                    int tv = (int)(w0 * tr->vv0 + w1 * tr->vv1 + w2 * tr->vv2);
                    if (tu < 0) tu = 0; else if (tu >= tx->w) tu = tx->w - 1;
                    if (tv < 0) tv = 0; else if (tv >= tx->h) tv = tx->h - 1;
                    const uint8_t* tp = tx->px + ((size_t)tv * (size_t)tx->w + (size_t)tu) * 4u;
                    if (tp[3] < 16) {
                        if (tr->has_base) { rr = tr->br; gg = tr->bg; bb = tr->bb; }
                        else continue;
                    } else {
                        rr = (tp[0] * rr) >> 7; if (rr > 255) rr = 255;
                        gg = (tp[1] * gg) >> 7; if (gg > 255) gg = 255;
                        bb = (tp[2] * bb) >> 7; if (bb > 255) bb = 255;
                    }
                }
                s_b2_zbuf[zi] = z;
                s_lobby_canvas[cy_canv * LOBBY_CW + cx_canv] = 0xFF000000u | (rr << 16) | (gg << 8) | bb;
            }
        }
    }
}
