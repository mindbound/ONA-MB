/*
 * Part of ONA-MB (https://github.com/mindbound/ONA-MB), a fork of OpenNARS for Applications.
 * The MIT License applies, see LICENSE.
 */

#ifndef H_CONFIG_MB
#define H_CONFIG_MB

/////////////////////////////
//  Profile: Maid Brain    //
/////////////////////////////
//Sizes for a reasoner that runs beside a Minecraft server (the Maid Brain mod):
//it observes and answers and rarely or never acts, it has names for many things,
//and it has to be small.
//- Chosen at build time:        sh build.sh -DNAR_PROFILE_MB
//- One value set for one build: sh build.sh -DNAR_PROFILE_MB -DMB_TABLE_SIZE=40
//- What a binary was built with: ./NAR sizes
//Config.h includes this file at its end: every value here replaces one of Config.h's.
//The values are first guesses, to be tuned on recorded play; see mb/README.md.

//Atomic terms. Above 255 an atom takes two bytes instead of one,
//which makes every term, event and implication larger.
#ifndef MB_ATOMS_MAX
#define MB_ATOMS_MAX 65535
#endif
//Concepts
#ifndef MB_CONCEPTS_MAX
#define MB_CONCEPTS_MAX 4096
#endif
//Operations. A concept holds OPERATIONS_MAX+2 implication tables,
//so this value and the next decide most of the memory.
#ifndef MB_OPERATIONS_MAX
#define MB_OPERATIONS_MAX 2
#endif
//Implications a table holds
#ifndef MB_TABLE_SIZE
#define MB_TABLE_SIZE 20
#endif

#undef ATOMS_MAX
#define ATOMS_MAX MB_ATOMS_MAX
#undef Atom
#if MB_ATOMS_MAX > 65535
#error "MB_ATOMS_MAX: at most 65535 (an atom takes two bytes at most)"
#elif MB_ATOMS_MAX > 255
#define Atom unsigned short
#else
#define Atom unsigned char
#endif
#undef CONCEPTS_MAX
#define CONCEPTS_MAX MB_CONCEPTS_MAX
#undef OPERATIONS_MAX
#define OPERATIONS_MAX MB_OPERATIONS_MAX
#undef TABLE_SIZE
#define TABLE_SIZE MB_TABLE_SIZE

//For experiments only, the profile sets neither: how much the reasoner derives.
//  -DMB_SEMANTIC_INFERENCE_NAL_LEVEL=4
//  -DMB_DECLARATIVE_IMPLICATIONS_CYCLE_PROCESS=false
//  -DMB_ANTICIPATION_FAILURE_CONFIDENCE=0.9
#ifdef MB_SEMANTIC_INFERENCE_NAL_LEVEL
#undef SEMANTIC_INFERENCE_NAL_LEVEL
#define SEMANTIC_INFERENCE_NAL_LEVEL MB_SEMANTIC_INFERENCE_NAL_LEVEL
#endif
#ifdef MB_ANTICIPATION_FAILURE_CONFIDENCE
#undef ANTICIPATION_FAILURE_CONFIDENCE_INITIAL
#define ANTICIPATION_FAILURE_CONFIDENCE_INITIAL MB_ANTICIPATION_FAILURE_CONFIDENCE
#endif
#ifdef MB_DECLARATIVE_IMPLICATIONS_CYCLE_PROCESS
#undef DECLARATIVE_IMPLICATIONS_CYCLE_PROCESS
#define DECLARATIVE_IMPLICATIONS_CYCLE_PROCESS MB_DECLARATIVE_IMPLICATIONS_CYCLE_PROCESS
#endif

#endif
