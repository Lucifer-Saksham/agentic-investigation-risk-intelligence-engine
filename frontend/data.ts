import {useEffect,useState} from 'react'
import {api,errorText} from './client'

export function useData<T>(path:string){
 const [data,D]=useState<T>(),[error,E]=useState('')
 useEffect(()=>{
  let live=true
  D(undefined);E('')
  api<T>(path).then(value=>{if(live)D(value)}).catch(reason=>{if(live)E(errorText(reason))})
  return()=>{live=false}
 },[path])
 return {data,error}
}
