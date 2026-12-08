"""Offline regression harness: actual router code; fake HA APIs and providers.
Run: python check_router_regression.py (no external dependencies).
Not a substitute for testing the full HA frontend/pipeline.
"""
import asyncio
import copy
import importlib
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace as NS


def module(name, **attrs):
    m = types.ModuleType(name)
    m.__dict__.update(attrs)
    sys.modules[name] = m
    return m


class Field:
    def __init__(self, key, default=None):
        self.key, self.default = key, default


class Schema:
    def __init__(self, schema): self.schema = schema


class Flow:
    def __init_subclass__(cls, **kwargs): super().__init_subclass__()
    async def async_set_unique_id(self, value): self.unique_id = value
    def _abort_if_unique_id_configured(self): pass
    def async_show_form(self, **kw): return dict(type='form', **kw)
    def async_show_menu(self, **kw): return dict(type='menu', **kw)
    def async_create_entry(self, **kw): return dict(type='create_entry', **kw)
    def async_abort(self, **kw): return dict(type='abort', **kw)
    def add_suggested_values_to_schema(self, schema, submitted): return schema


class Entity: pass
class HAError(Exception): pass
class IntentResponse:
    def __init__(self, language): self.speech, self.reprompt = {}, {}
    def async_set_error(self, code, message): self.error = message


module('voluptuous', Schema=Schema, Optional=Field, Required=Field, Invalid=ValueError)
ha = module('homeassistant'); ha.__path__=[]
ha.config_entries = module('homeassistant.config_entries', ConfigFlow=Flow, OptionsFlow=Flow, OptionsFlowWithReload=Flow, ConfigEntry=object)
ha.core = module('homeassistant.core', HomeAssistant=object)
module('homeassistant.const', MATCH_ALL='*')
module('homeassistant.exceptions', HomeAssistantError=HAError)
ha.helpers = module('homeassistant.helpers'); ha.helpers.__path__=[]
ha.helpers.entity_registry = module('homeassistant.helpers.entity_registry', async_get=lambda h: h.registry)
ha.helpers.intent = module('homeassistant.helpers.intent', IntentResponse=IntentResponse, IntentResponseErrorCode=NS(UNKNOWN='unknown'))
module('homeassistant.helpers.entity_platform', AddEntitiesCallback=object)
sel=module('homeassistant.helpers.selector', SelectSelectorMode=NS(DROPDOWN='dropdown'))
ha.helpers.selector=sel
for name in ['SelectSelector','SelectSelectorConfig','TextSelector','EntitySelector','EntitySelectorConfig','BooleanSelector']:
    setattr(sel, name, lambda *args, **kw: NS(args=args, **kw))
ha.components=module('homeassistant.components'); ha.components.__path__=[]
async def converse(**kw):
    kw['hass'].agent_calls.append(kw['agent_id'])
    return NS(response=NS(speech={'plain':{'speech':'Hello'}}, reprompt={}))
ha.components.conversation=module('homeassistant.components.conversation', ConversationEntity=Entity, ConversationResult=lambda **kw:NS(**kw), async_converse=converse)
ha.components.tts=module('homeassistant.components.tts', TextToSpeechEntity=Entity, get_engine_instance=lambda h,k:h.engines.get(k))
sp=module('custom_components.speaker_id'); sp.__path__=[]
module('custom_components.speaker_id.api', get_speaker=lambda h:NS(speaker=h.speaker) if h.speaker else None)
cf=importlib.import_module('custom_components.speaker_id_router.config_flow')
cv=importlib.import_module('custom_components.speaker_id_router.conversation')
tt=importlib.import_module('custom_components.speaker_id_router.tts')
marker=importlib.import_module('custom_components.speaker_id_router.marker')
SAT='assist_satellite.kitchen'; OTHER='assist_satellite.bedroom'

def prof(speaker='',agent='default',voice='Default',enabled=True,engine='tts.edge_tts'):
    return dict(enabled=enabled,name=speaker or 'Default',speaker_id=speaker,agent='conversation.'+agent,tts_engine=engine,tts_voice=voice)


def opts(mode='shared'):
    return dict(mode=mode, profiles={'default':prof(),'p1':prof('pepa','pepa','Kelly'),'p2':prof('pavlina','pavlina','Joey')},satellite_overrides={})


class Engine:
    default_language='cs-CZ'; supported_languages=['cs-CZ']; supported_options=['voice']; default_options={}
    def __init__(self, voices): self.voices=voices; self.calls=[]
    def async_get_supported_voices(self, language): return [NS(voice_id=x,name=x) for x in self.voices] if language=='cs-CZ' else []
    async def internal_async_get_tts_audio(self,message,language,options):
        self.calls.append((message,language,options)); return 'mp3',b'audio'


class Hass:
    def __init__(self):
        self.speaker=None; self.agent_calls=[]; self.config=NS(language='cs')
        self.engines={'tts.edge_tts':Engine(['Kelly','Joey','Default']),'tts.other':Engine(['Other','Kelly'])}
        self.registry=NS(async_get=lambda e:NS(device_id={SAT:'device-kitchen',OTHER:'device-bedroom'}.get(e)))
        self.states=NS(async_entity_ids=lambda domain:list(self.engines),get=lambda e:NS(attributes={'friendly_name':e}))
        self.items=[{'id':'pepa','speaker':'wrong-alias','speaker_id':'another-alias','name':'Pepa'},{'id':'pavlina','name':'Pavlína'}]
        async def service(*a,**kw): return {'speakers':self.items}
        self.services=NS(has_service=lambda *a:True,async_call=service)


def flow(h, options, scope='global', key='p1', sat=SAT):
    f=cf.SpeakerIDRouterOptionsFlow(); f.config_entry=NS(options=options); f.hass=h
    f._profile_scope=scope; f._selected_profile_key=key; f._selected_satellite=sat
    return f


class Regression(unittest.IsolatedAsyncioTestCase):
    def setUp(self): self.h=Hass()
    async def route(self, options, speaker, expected_agent, expected_profile, expected_voice, satellite=None, device=None, engine='tts.edge_tts'):
        self.h.speaker=speaker
        entry=NS(entry_id='router',options=options)
        conversation=cv.SpeakerIDRouterEntity(entry); conversation.hass=self.h; conversation.entity_id='conversation.speaker_id_router'
        request=NS(conversation_id=None,satellite_id=satellite,device_id=device,text='Test',context=None,language='cs-CZ',extra_system_prompt=None)
        result=await conversation.async_process(request)
        self.assertEqual(self.h.agent_calls[-1],expected_agent)
        speech=result.response.speech['plain']['speech']
        self.assertEqual(marker.extract_marker(speech),(expected_profile,satellite or device or 'no-satellite','Hello'))
        tts=tt.SpeakerIDRouterTTSEntity(self.h,entry); tts.hass=self.h; tts.entity_id='tts.speaker_id_router'
        self.assertEqual(await tts.async_get_tts_audio(speech,'cs-CZ',{}),('mp3',b'audio'))
        self.assertEqual(self.h.engines[engine].calls[-1],('Hello','cs-CZ',{'voice':expected_voice}))

    async def test_unmodified_0210_shared(self):
        for speaker, agent, key, voice in [(' PEPA ','conversation.pepa','p1','Kelly'),('pavlina','conversation.pavlina','p2','Joey'),('stranger','conversation.default','default','Default'),(None,'conversation.default','default','Default')]:
            await self.route(opts(),speaker,agent,key,voice)

    async def test_0210_satellite_override_and_device_resolution(self):
        o=opts('per_satellite'); o['satellite_overrides'][SAT]={'p1':prof('pepa','kitchen','Other',engine='tts.other')}
        await self.route(o,'pepa','conversation.kitchen','p1','Other',satellite=SAT,engine='tts.other')
        await self.route(o,'pepa','conversation.kitchen','p1','Other',device='device-kitchen',engine='tts.other')
        await self.route(o,'pepa','conversation.pepa','p1','Kelly',satellite=OTHER)

    async def test_original_speaker_service_precedence(self):
        self.assertEqual({x['value'] for x in await cf._speaker_options(self.h)},{'pepa','pavlina'})

    async def test_edit_shared_roundtrip(self):
        o=opts(); before=copy.deepcopy(o)
        f=flow(self.h,o); result=await f.async_step_edit_profile(dict(speaker_id=' PEPA ',name='Pepa',agent='conversation.changed',tts_engine='tts.other',tts_voice_choice='tts.other::Other'))
        self.assertEqual(result['type'],'create_entry'); saved=result['data']
        self.assertEqual(saved['profiles']['p1'],prof('pepa','changed','Other',engine='tts.other')|{'name':'Pepa'})
        self.assertEqual(saved['profiles']['p2'],before['profiles']['p2']); self.assertEqual(o,before)
        await self.route(saved,'pepa','conversation.changed','p1','Other',engine='tts.other')
        await self.route(saved,'pavlina','conversation.pavlina','p2','Joey')

    async def test_edit_inherited_satellite_only_one_slot(self):
        o=opts('per_satellite'); o['satellite_overrides'][OTHER]={'p2':{'enabled':False}}; before=copy.deepcopy(o)
        f=flow(self.h,o,'satellite'); result=await f.async_step_edit_profile({'agent':'conversation.local'})
        saved=result['data']; self.assertEqual(set(saved['satellite_overrides'][SAT]),{'p1'})
        self.assertTrue(saved['satellite_overrides'][SAT]['p1']['enabled']); self.assertEqual(saved['profiles'],before['profiles']); self.assertEqual(saved['satellite_overrides'][OTHER],before['satellite_overrides'][OTHER]); self.assertEqual(o,before)
        await self.route(saved,'pepa','conversation.local','p1','Kelly',satellite=SAT)
        await self.route(saved,'pavlina','conversation.pavlina','p2','Joey',satellite=SAT)
        await self.route(saved,'pepa','conversation.pepa','p1','Kelly',satellite=OTHER)

    async def test_legacy_partial_local_profile_not_reused(self):
        o=opts('per_satellite'); o['profiles'].pop('p1'); o['satellite_overrides'][SAT]={'p1':{'speaker_id':'pepa','agent':'conversation.pepa','tts_engine':'tts.edge_tts','tts_voice':'Kelly'}}
        f=flow(self.h,o,'satellite'); self.assertEqual(cf._available_profile_key(f._profiles_for_scope()),'p3')
        r=await f.async_step_edit_profile({'name':'Pepa'}); self.assertTrue(r['data']['satellite_overrides'][SAT]['p1']['enabled'])
        await self.route(r['data'],'pepa','conversation.pepa','p1','Kelly',satellite=SAT)

    async def test_add_from_one_form(self):
        o=opts(); f=flow(self.h,o); form=await f.async_step_add_profile(); self.assertEqual(f._selected_profile_key,'p3')
        self.assertEqual(set(x.key for x in form['data_schema'].schema),{'speaker_id','speaker_id_manual','name','agent','tts_engine','tts_voice_choice','tts_voice_manual'})
        r=await f.async_step_edit_profile({'speaker_id_manual':' NewPerson ','name':'New','agent':'conversation.new','tts_engine':'tts.other','tts_voice_choice':'tts.other::Other'})
        await self.route(r['data'],'newperson','conversation.new','p3','Other',engine='tts.other')

    async def test_wrong_voice_and_duplicate_rejected(self):
        f=flow(self.h,opts()); r=await f.async_step_edit_profile({'tts_engine':'tts.other','tts_voice_choice':'tts.edge_tts::Kelly'}); self.assertEqual(r['errors'],{'tts_voice_choice':'voice_engine_mismatch'})
        r=await f.async_step_edit_profile({'speaker_id':'pavlina'}); self.assertEqual(r['errors'],{'speaker_id':'duplicate_speaker'})

    async def test_manual_speaker_and_voice_override_dropdown(self):
        f=flow(self.h,opts()); r=await f.async_step_edit_profile({'speaker_id':'bad','speaker_id_manual':'pepa','tts_engine':'tts.other','tts_voice_choice':'tts.edge_tts::Kelly','tts_voice_manual':'manual-id'})
        self.assertEqual(r['data']['profiles']['p1']['speaker_id'],'pepa'); self.assertEqual(r['data']['profiles']['p1']['tts_voice'],'manual-id')

    async def test_disable_and_restore_shared(self):
        f=flow(self.h,opts('per_satellite'),'satellite'); r=await f.async_step_delete_profile({'confirm':True}); saved=r['data']; self.assertFalse(saved['satellite_overrides'][SAT]['p1']['enabled'])
        await self.route(saved,'pepa','conversation.default','default','Default',satellite=SAT)
        await self.route(saved,'pepa','conversation.pepa','p1','Kelly',satellite=OTHER)
        f=flow(self.h,saved,'satellite'); r=await f.async_step_inherit_profile({'confirm':True}); self.assertNotIn(SAT,r['data']['satellite_overrides'])
        await self.route(r['data'],'pepa','conversation.pepa','p1','Kelly',satellite=SAT)

    async def test_default_cannot_be_disabled(self):
        f=flow(self.h,opts(),key='default'); self.assertEqual((await f.async_step_delete_profile({'confirm':True}))['type'],'abort')
        r=await f.async_step_edit_profile({'name':'Fallback','speaker_id':'wrong'}); self.assertEqual(r['data']['profiles']['default']['speaker_id'],''); self.assertTrue(r['data']['profiles']['default']['enabled'])

    async def test_engine_change_cannot_inherit_wrong_voice(self):
        f=flow(self.h,opts('per_satellite'),'satellite'); r=await f.async_step_edit_profile({'tts_engine':'tts.other','tts_voice_choice':cf.VOICE_DEFAULT}); self.assertEqual(r['errors'],{'tts_voice_choice':'inherited_voice_mismatch'})

    async def test_saved_id_not_in_service_list(self):
        self.h.items=[]; f=flow(self.h,opts()); r=await f.async_step_edit_profile({'name':'New name'}); await self.route(r['data'],'pepa','conversation.pepa','p1','Kelly')

    async def test_mode_switch_preserves_data(self):
        o=opts('per_satellite'); o['satellite_overrides'][SAT]={'p1':{'enabled':False}}; f=flow(self.h,o); r=await f.async_step_mode({'mode':'shared'}); self.assertEqual(r['data']['profiles'],o['profiles']); self.assertEqual(r['data']['satellite_overrides'],o['satellite_overrides']); await self.route(r['data'],'pepa','conversation.pepa','p1','Kelly',satellite=SAT)

    async def test_diagnostic_logs_capture_routing_and_fallback(self):
        for speaker, agent, key, voice, reason in [
            ('pepa','conversation.pepa','p1','Kelly','matched speaker'),
            ('stranger','conversation.default','default','Default','no enabled matching profile'),
            (None,'conversation.default','default','Default','no speaker in current run')]:
            with self.assertLogs('custom_components.speaker_id_router', level='DEBUG') as logs:
                await self.route(opts(),speaker,agent,key,voice)
            output='\\n'.join(logs.output)
            for fragment in ('SID-DIAG conversation entered', 'SID-DIAG speaker lookup',
                             'SID-DIAG effective profiles', 'SID-DIAG selected',
                             reason, 'SID-DIAG agent returned', 'SID-DIAG TTS entered',
                             'SID-DIAG TTS selected'):
                self.assertIn(fragment,output)
            self.assertNotIn("'Hello'",output)

    async def test_initial_setup_requires_valid_default(self):
        f=cf.SpeakerIDRouterConfigFlow(); f.hass=self.h
        result=await f.async_step_user({})
        self.assertEqual(result['errors'],{'agent':'agent_required'})
        result=await f.async_step_user({'agent':'conversation.default'})
        self.assertEqual(result['errors'],{'tts_engine':'engine_required'})
        result=await f.async_step_user({'agent':'conversation.default','tts_engine':'tts.edge_tts','tts_voice_choice':'tts.edge_tts::Default'})
        self.assertEqual(result['type'],'create_entry')
        await self.route(result['options'],'unknown','conversation.default','default','Default')

    async def test_existing_missing_default_opens_editor(self):
        options=opts(); options['profiles'].pop('default')
        f=flow(self.h,options)
        result=await f.async_step_init()
        self.assertEqual(result['step_id'],'edit_profile')
        self.assertEqual(f._selected_profile_key,'default')
        result=await f.async_step_edit_profile({'agent':'conversation.default','tts_engine':'tts.edge_tts','tts_voice_choice':'tts.edge_tts::Default'})
        await self.route(result['data'],'stranger','conversation.default','default','Default')
        await self.route(result['data'],'pepa','conversation.pepa','p1','Kelly')

if __name__=='__main__': unittest.main(verbosity=2)
